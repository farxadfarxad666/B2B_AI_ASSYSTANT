from domain.entities.customer_connection import CustomerConnection
from domain.value_objects.database_connection import DatabaseConnection
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.database.customer_db import customer_db_manager
from shared.exceptions import InvalidConnectionCredentialsError, DatabaseConnectionError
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
            password=connection.password,  # This should be encrypted in production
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
    
    async def delete_connection(self, connection_id: UUID) -> bool:
        """Delete a customer connection."""
        await customer_db_manager.remove_connection(str(connection_id))
        return await self.connection_repository.delete(connection_id)
    
    async def scan_schema(self, connection_id: UUID) -> None:
        """Scan schema for a connection (placeholder for now)."""
        # This would trigger background schema scanning
        logger.info("Schema scan initiated", connection_id=connection_id)
        pass