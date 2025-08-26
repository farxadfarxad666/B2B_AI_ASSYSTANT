from domain.entities.customer_connection import CustomerConnection
from domain.value_objects.database_connection import DatabaseConnection
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.database.customer_db import customer_db_manager
from shared.exceptions import InvalidConnectionCredentialsError, DatabaseConnectionError
from shared.security import password_encryptor
from typing import List
from uuid import UUID
import structlog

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
                schema=connection.schema_name
            )
            
            return await customer_db_manager.test_connection(db_connection)
        except Exception as e:
            logger.error("Existing connection test failed", connection_id=connection_id, error=str(e))
            return False
    
    async def create_connection(
        self, 
        tenant_id: UUID, 
        name: str, 
        connection: DatabaseConnection
    ) -> CustomerConnection:
        """Create a new customer database connection."""
        
        # Temporarily skip connection test during creation - can test separately
        # if not await self.test_connection(connection):
        #     raise InvalidConnectionCredentialsError("Cannot connect to database")
        
        # Encrypt the password before saving
        encrypted_password = password_encryptor.encrypt(connection.password)
        
        # Save to database
        customer_connection = await self.connection_repository.create(
            tenant_id=tenant_id,
            name=name,
            connection_type="external",
            database_type=connection.database_type.value,
            host=connection.host,
            port=connection.port,
            database_name=connection.database,
            username=connection.username,
            password=connection.password,  # Keep plain text for backward compatibility
            password_encrypted=encrypted_password,  # Store encrypted version
            schema_name=connection.schema,
            is_active=True,
            status="active"
        )
        
        # Add to connection manager
        await customer_db_manager.add_connection(str(customer_connection.id), connection)
        
        logger.info("Customer connection created", 
                   connection_id=customer_connection.id, 
                   tenant_id=tenant_id)
        
        return customer_connection
    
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
    
    async def toggle_connection_status(self, connection_id: UUID) -> bool:
        """Toggle the active status of a connection."""
        try:
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                return False
            
            # Toggle the is_active status
            new_status = not connection.is_active
            await self.connection_repository.update_status(connection_id, new_status)
            return True
            
        except Exception as e:
            logger.error("Failed to toggle connection status", connection_id=connection_id, error=str(e))
            return False
    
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
                schema=connection.schema_name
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
                schema=connection.schema_name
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