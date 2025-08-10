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
        
        if not await self.test_connection(connection):
            raise InvalidConnectionCredentialsError("Cannot connect to database")
        
        encrypted_creds = customer_db_manager._encrypt_credentials(
            f"{connection.username}:{connection.password}@{connection.host}:{connection.port}/{connection.database}"
        )
        
        customer_connection = CustomerConnection(
            tenant_id=tenant_id,
            name=name,
            database_type=connection.database_type,
            encrypted_credentials=encrypted_creds
        )
        
        # Save to database
        await self.connection_repository.create(
            tenant_id=customer_connection.tenant_id,
            name=customer_connection.name,
            database_type=customer_connection.database_type.value,
            encrypted_credentials=customer_connection.encrypted_credentials,
            is_active=customer_connection.is_active,
            status=customer_connection.status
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