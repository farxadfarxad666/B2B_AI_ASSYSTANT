from .base import BaseDatabase
from shared.exceptions import DatabaseConnectionError, InvalidConnectionCredentialsError
from shared.constants import DatabaseType
from domain.value_objects.database_connection import DatabaseConnection
from cryptography.fernet import Fernet
from config import settings
from typing import Dict, Optional
import asyncio
import structlog

logger = structlog.get_logger()


class CustomerDatabaseManager:
    """Manages connections to customer databases."""
    
    def __init__(self):
        self._connections: Dict[str, BaseDatabase] = {}
        self._cipher = Fernet(settings.encryption_key.encode())
    
    def _encrypt_credentials(self, credentials: str) -> str:
        """Encrypt database credentials."""
        return self._cipher.encrypt(credentials.encode()).decode()
    
    def _decrypt_credentials(self, encrypted_credentials: str) -> str:
        """Decrypt database credentials."""
        return self._cipher.decrypt(encrypted_credentials.encode()).decode()
    
    def _build_connection_url(self, connection: DatabaseConnection) -> str:
        """Build database URL from connection parameters."""
        if connection.database_type == DatabaseType.POSTGRESQL:
            return f"postgresql+asyncpg://{connection.username}:{connection.password}@{connection.host}:{connection.port}/{connection.database}"
        elif connection.database_type == DatabaseType.MYSQL:
            return f"mysql+aiomysql://{connection.username}:{connection.password}@{connection.host}:{connection.port}/{connection.database}"
        else:
            raise InvalidConnectionCredentialsError(
                f"Unsupported database type: {connection.database_type}"
            )
    
    async def test_connection(self, connection: DatabaseConnection) -> bool:
        """Test if connection to customer database is valid."""
        try:
            connection_url = self._build_connection_url(connection)
            test_db = BaseDatabase(connection_url)
            
            # Test connection with timeout
            async with asyncio.timeout(10):
                async for session in test_db.get_session():
                    await session.execute("SELECT 1")
                    break
            
            await test_db.close()
            return True
            
        except Exception as e:
            logger.error("Connection test failed", error=str(e), host=connection.host)
            return False
    
    async def add_connection(self, connection_id: str, connection: DatabaseConnection) -> None:
        """Add and store customer database connection."""
        if not await self.test_connection(connection):
            raise InvalidConnectionCredentialsError("Failed to connect to database")
        
        try:
            connection_url = self._build_connection_url(connection)
            db = BaseDatabase(connection_url)
            self._connections[connection_id] = db
            
            logger.info("Customer database connection added", connection_id=connection_id)
            
        except Exception as e:
            logger.error("Failed to add connection", connection_id=connection_id, error=str(e))
            raise DatabaseConnectionError(f"Failed to add database connection: {str(e)}")
    
    async def get_connection(self, connection_id: str) -> Optional[BaseDatabase]:
        """Get customer database connection."""
        return self._connections.get(connection_id)
    
    async def remove_connection(self, connection_id: str) -> None:
        """Remove customer database connection."""
        if connection_id in self._connections:
            await self._connections[connection_id].close()
            del self._connections[connection_id]
            logger.info("Customer database connection removed", connection_id=connection_id)
    
    async def close_all(self) -> None:
        """Close all customer database connections."""
        for connection_id, db in self._connections.items():
            await db.close()
            logger.info("Closed customer database connection", connection_id=connection_id)
        self._connections.clear()


# Global instance
customer_db_manager = CustomerDatabaseManager()