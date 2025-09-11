from domain.entities.customer_connection import CustomerConnection
from domain.value_objects.database_connection import DatabaseConnection
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.database.customer_db import customer_db_manager
from shared.exceptions import InvalidConnectionCredentialsError, DatabaseConnectionError
from shared.security import password_encryptor
from typing import List, Dict, Optional
from uuid import UUID
import structlog
import asyncio

logger = structlog.get_logger()


class ConnectionService:
    """Service for managing customer database connections."""
    
    def __init__(self, connection_repository: ConnectionRepository):
        self.connection_repository = connection_repository
    
    async def test_connection(self, connection: DatabaseConnection) -> bool:
        """Test if database connection is valid."""
        try:
            return await customer_db_manager.test_connection(connection)
        except Exception as e:
            logger.error("Connection test failed", error=str(e))
            return False
    
    async def test_existing_connection(self, connection_id: UUID) -> bool:
        """Test an existing connection using stored credentials."""
        try:
            # Get the connection from database
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                logger.error("Connection not found for testing", connection_id=connection_id)
                return False
            
            # Create DatabaseConnection object from stored data
            from shared.constants import DatabaseType
            db_connection = DatabaseConnection(
                database_type=connection.database_type,
                host=connection.host,
                port=connection.port,
                database=connection.database_name,
                username=connection.username,
                password=connection.password,  # This will be decrypted by the repository
                schema=connection.schema_name,
                # Include Supabase-specific fields
                supabase_url=connection.supabase_url if hasattr(connection, 'supabase_url') else None,
                supabase_key=connection.supabase_key if hasattr(connection, 'supabase_key') else None,
                # Include MongoDB-specific fields
                mongodb_connection_string=connection.mongodb_connection_string if hasattr(connection, 'mongodb_connection_string') else None,
                mongodb_auth_database=connection.mongodb_auth_database if hasattr(connection, 'mongodb_auth_database') else None
            )
            
            return await customer_db_manager.test_connection(db_connection)
        except Exception as e:
            logger.error("Existing connection test failed", connection_id=connection_id, error=str(e))
            return False
    
    async def create_connection(
        self, 
        tenant_id: UUID, 
        name: str, 
        connection: DatabaseConnection,
        auto_learn: bool = True,
        mongodb_connection_string: Optional[str] = None,
        mongodb_auth_database: Optional[str] = None,
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None
    ) -> CustomerConnection:
        """Create a new customer database connection."""
        
        # Test the connection before saving
        if not await self.test_connection(connection):
            raise InvalidConnectionCredentialsError("Cannot connect to database")
        
        # Encrypt the password before saving (if it exists)
        encrypted_password = password_encryptor.encrypt(connection.password) if connection.password else None
        
        # Set initial status based on auto_learn setting
        initial_status = "learning" if auto_learn else "active"
        
        # For Supabase, derive the host and database info for display
        if connection.database_type == DatabaseType.SUPABASE and supabase_url:
            import re
            match = re.match(r'https://([^.]+)\.supabase\.co', supabase_url)
            if match:
                project_ref = match.group(1)
                # Use pooler connection info for display
                display_host = "aws-1-eu-central-1.pooler.supabase.com"
                display_port = 5432
                display_database = "postgres"
                display_username = f"postgres.{project_ref}"
        else:
            display_host = connection.host
            display_port = connection.port
            display_database = connection.database
            display_username = connection.username
        
        # Save to database with all fields including MongoDB/Supabase specific ones
        customer_connection = await self.connection_repository.create(
            tenant_id=tenant_id,
            name=name,
            connection_type="external",
            database_type=connection.database_type.value,
            host=display_host,
            port=display_port,
            database_name=display_database,
            username=display_username,
            password=connection.password,  # Keep plain text for backward compatibility
            password_encrypted=encrypted_password,  # Store encrypted version
            schema_name=connection.schema,
            is_active=False if auto_learn else True,  # Not active during learning
            status=initial_status,
            mongodb_connection_string=mongodb_connection_string,
            mongodb_auth_database=mongodb_auth_database,
            supabase_url=supabase_url,
            supabase_key=supabase_key,
            # Explicitly set Excel fields to None to avoid type casting issues
            excel_file_path=None,
            excel_file_data=None,
            excel_file_name=None,
            excel_file_size=None
        )
        
        # Add to connection manager
        await customer_db_manager.add_connection(str(customer_connection.id), connection)
        
        logger.info("Customer connection created", 
                   connection_id=customer_connection.id, 
                   tenant_id=tenant_id,
                   status=initial_status)
        
        # Trigger auto-learning if enabled
        if auto_learn:
            asyncio.create_task(self._start_auto_learning(customer_connection.id, tenant_id))
        
        return customer_connection
    
    async def _start_auto_learning(self, connection_id: UUID, tenant_id: UUID):
        """Start the automated learning process for a new connection"""
        try:
            logger.info("🎓 Starting auto-learning for connection", connection_id=connection_id)
            
            # Wait a bit for the connection to be fully established
            await asyncio.sleep(2)
            
            # Get the schema for this connection
            from services.schema_cache_service import SchemaCacheService
            from infrastructure.database.internal_db import get_internal_db
            
            async for db in get_internal_db():
                schema_service = SchemaCacheService(self.connection_repository, db)
                schema = await schema_service.get_cached_schema(connection_id)
                
                if schema:
                    # Initialize AI components
                    from services.ai_intelligence.auto_learner import DatabaseAutoLearner
                    from services.ai_intelligence.ai_coordinator import AIIntelligenceCoordinator as AICoordinator
                    from services.ai_intelligence.query_learning import QueryLearningSystem
                    from infrastructure.external_services.llm_service import LLMService
                    
                    llm_service = LLMService()
                    learning_system = QueryLearningSystem()
                    ai_coordinator = AICoordinator(llm_service, learning_system)
                    auto_learner = DatabaseAutoLearner(ai_coordinator, learning_system)
                    
                    # Start learning phase
                    learning_result = await auto_learner.start_learning_phase(connection_id, schema)
                    
                    logger.info("📚 Auto-learning initiated", 
                              connection_id=connection_id,
                              session_id=learning_result.get('session_id'),
                              estimated_completion=learning_result.get('estimated_completion'))
                    
                    # Wait for learning to complete (in background)
                    session_id = learning_result.get('session_id')
                    if session_id:
                        # Check status periodically
                        for _ in range(24):  # Check for up to 4 minutes (24 * 10 seconds)
                            await asyncio.sleep(10)
                            status = await auto_learner.get_learning_status(session_id)
                            
                            if status.get('status') in ['ready', 'failed']:
                                break
                        
                        # Update connection status based on learning result
                        final_status = await auto_learner.get_learning_status(session_id)
                        if final_status.get('readiness_score', 0) >= 0.8:
                            await self.connection_repository.update_status(
                                connection_id, 
                                status='active', 
                                is_active=True
                            )
                            logger.info("✅ Connection ready after auto-learning", 
                                      connection_id=connection_id,
                                      readiness_score=final_status.get('readiness_score'))
                        else:
                            await self.connection_repository.update_status(
                                connection_id, 
                                status='needs_review', 
                                is_active=True
                            )
                            logger.warning("⚠️ Connection needs review after auto-learning", 
                                         connection_id=connection_id,
                                         readiness_score=final_status.get('readiness_score'))
                else:
                    logger.error("Failed to get schema for auto-learning", connection_id=connection_id)
                    await self.connection_repository.update_status(
                        connection_id, 
                        status='active', 
                        is_active=True
                    )
                    
        except Exception as e:
            logger.error("Auto-learning failed", connection_id=connection_id, error=str(e))
            # Fallback to active status on error
            try:
                await self.connection_repository.update_status(
                    connection_id, 
                    status='active', 
                    is_active=True
                )
            except:
                pass
    
    async def get_tenant_connections(self, tenant_id: UUID) -> List[CustomerConnection]:
        """Get all connections for a tenant."""
        return await self.connection_repository.get_by_tenant(tenant_id)
    
    async def get_all_connections(self) -> List[CustomerConnection]:
        """Get all connections across all tenants (for super_admin)."""
        return await self.connection_repository.get_all()
    
    async def get_connection_by_id(self, connection_id: UUID) -> CustomerConnection:
        """Get a connection by its ID."""
        return await self.connection_repository.get_by_id(connection_id)
    
    async def delete_connection(self, connection_id: UUID) -> bool:
        """Delete a customer connection."""
        await customer_db_manager.remove_connection(str(connection_id))
        return await self.connection_repository.delete(connection_id)
    
    async def toggle_connection_status(self, connection_id: UUID):
        """Toggle the active status of a connection and return the updated connection."""
        try:
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                return None
            
            # Toggle the is_active status
            new_status = not connection.is_active
            await self.connection_repository.update_status(connection_id, is_active=new_status)
            
            # Return the updated connection
            return await self.connection_repository.get_by_id(connection_id)
            
        except Exception as e:
            logger.error("Failed to toggle connection status", connection_id=connection_id, error=str(e))
            return None
    
    async def scan_schema(self, connection_id: UUID) -> None:
        """Scan schema for a connection (placeholder for now)."""
        # This would trigger background schema scanning
        logger.info("Schema scan initiated", connection_id=connection_id)
    
    async def get_schema_info(self, connection_id: UUID) -> List[dict]:
        """Get database schema information."""
        try:
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise Exception("Connection not found")
            
            # Create DatabaseConnection object
            from shared.constants import DatabaseType
            db_connection = DatabaseConnection(
                database_type=connection.database_type,
                host=connection.host,
                port=connection.port,
                database=connection.database_name,
                username=connection.username,
                password=connection.password,
                schema=connection.schema_name,
                # Include Supabase-specific fields
                supabase_url=connection.supabase_url if hasattr(connection, 'supabase_url') else None,
                supabase_key=connection.supabase_key if hasattr(connection, 'supabase_key') else None,
                # Include MongoDB-specific fields
                mongodb_connection_string=connection.mongodb_connection_string if hasattr(connection, 'mongodb_connection_string') else None,
                mongodb_auth_database=connection.mongodb_auth_database if hasattr(connection, 'mongodb_auth_database') else None
            )
            
            # Get schema information from the database manager
            schema_info = await customer_db_manager.get_schema_info(db_connection)
            return schema_info
            
        except Exception as e:
            logger.error("Failed to get schema info", connection_id=connection_id, error=str(e))
            raise
    
    async def get_table_sample_data(self, connection_id: UUID, schema_name: str, table_name: str, limit: int = 5) -> List[dict]:
        """Get sample data from a specific table."""
        try:
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise Exception("Connection not found")
            
            # Create DatabaseConnection object
            from shared.constants import DatabaseType
            db_connection = DatabaseConnection(
                database_type=connection.database_type,
                host=connection.host,
                port=connection.port,
                database=connection.database_name,
                username=connection.username,
                password=connection.password,
                schema=connection.schema_name,
                # Include Supabase-specific fields
                supabase_url=connection.supabase_url if hasattr(connection, 'supabase_url') else None,
                supabase_key=connection.supabase_key if hasattr(connection, 'supabase_key') else None,
                # Include MongoDB-specific fields
                mongodb_connection_string=connection.mongodb_connection_string if hasattr(connection, 'mongodb_connection_string') else None,
                mongodb_auth_database=connection.mongodb_auth_database if hasattr(connection, 'mongodb_auth_database') else None
            )
            
            # Get sample data from the database manager
            sample_data = await customer_db_manager.get_table_sample_data(
                db_connection, schema_name, table_name, limit
            )
            return sample_data
            
        except Exception as e:
            logger.error("Failed to get table sample data", 
                        connection_id=connection_id, 
                        table=f"{schema_name}.{table_name}",
                        error=str(e))
            raise
        pass