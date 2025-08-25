from .base import BaseDatabase
from shared.exceptions import DatabaseConnectionError, InvalidConnectionCredentialsError
from shared.constants import DatabaseType
from domain.value_objects.database_connection import DatabaseConnection
from cryptography.fernet import Fernet
from config import settings
from typing import Dict, Optional
from sqlalchemy import text
import asyncio
import structlog
import os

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
    
    def _resolve_host(self, host: str) -> str:
        """Resolve host for Docker environment."""
        # If running in Docker and host is localhost, translate to Docker gateway
        if (host in ['localhost', '127.0.0.1'] and 
            os.path.exists('/.dockerenv')):  # Check if running in Docker
            try:
                # Try to get Docker gateway IP from network config
                with open('/proc/net/route', 'r') as f:
                    for line in f:
                        fields = line.strip().split()
                        if fields[1] == '00000000':  # Default route
                            gateway_hex = fields[2]
                            # Convert hex to IP
                            gateway_ip = '.'.join(str(int(gateway_hex[i:i+2], 16)) 
                                                for i in range(6, -1, -2))
                            return gateway_ip
            except (FileNotFoundError, IndexError, ValueError):
                pass
            
            # Fallback to common Docker gateway
            return '172.18.0.1'
        return host
    
    def _build_connection_url(self, connection: DatabaseConnection) -> str:
        """Build database URL from connection parameters."""
        resolved_host = self._resolve_host(connection.host)
        
        if connection.database_type == DatabaseType.POSTGRESQL:
            return f"postgresql+asyncpg://{connection.username}:{connection.password}@{resolved_host}:{connection.port}/{connection.database}"
        elif connection.database_type == DatabaseType.MYSQL:
            return f"mysql+aiomysql://{connection.username}:{connection.password}@{resolved_host}:{connection.port}/{connection.database}"
        else:
            raise InvalidConnectionCredentialsError(
                f"Unsupported database type: {connection.database_type}"
            )
    
    async def test_connection(self, connection: DatabaseConnection) -> bool:
        """Test if connection to customer database is valid."""
        original_host = connection.host
        resolved_host = self._resolve_host(connection.host)
        
        try:
            connection_url = self._build_connection_url(connection)
            logger.info("Testing database connection", 
                       original_host=original_host, 
                       resolved_host=resolved_host, 
                       port=connection.port,
                       database=connection.database,
                       connection_url_masked=connection_url.replace(connection.password, "***"))
            
            test_db = BaseDatabase(connection_url)
            
            # Test connection with timeout
            async with asyncio.timeout(10):
                async for session in test_db.get_session():
                    result = await session.execute(text("SELECT 1"))
                    logger.info("Connection test successful", host=resolved_host, port=connection.port)
                    break
            
            await test_db.close()
            return True
            
        except asyncio.TimeoutError as e:
            logger.error("Connection test failed - timeout", 
                        error=f"Timeout after 10 seconds: {str(e)}", 
                        original_host=original_host,
                        resolved_host=resolved_host,
                        port=connection.port)
            return False
        except Exception as e:
            logger.error("Connection test failed", 
                        error=str(e), 
                        error_type=type(e).__name__,
                        original_host=original_host,
                        resolved_host=resolved_host,
                        port=connection.port)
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