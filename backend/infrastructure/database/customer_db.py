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
        # Handle special container names that should map to localhost ports
        # Only apply when NOT running in Docker (for local development)
        if not os.path.exists('/.dockerenv'):
            container_port_mapping = {
                'adventureworks-postgres': ('localhost', 5433),
                'ai-postgres': ('localhost', 5432),
            }
            
            if host in container_port_mapping:
                resolved_host, _ = container_port_mapping[host]
                logger.info(f"Resolving container hostname for local dev", 
                           original=host, resolved=resolved_host)
                return resolved_host
        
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
        
        # Handle special container port mappings (only for local development)
        if not os.path.exists('/.dockerenv'):
            container_port_mapping = {
                'adventureworks-postgres': 5433,
                'ai-postgres': 5432,
            }
            # Use mapped port if hostname is a known container
            port = container_port_mapping.get(connection.host, connection.port)
        else:
            # In Docker, use the actual port
            port = connection.port
        
        if connection.database_type == DatabaseType.POSTGRESQL:
            return f"postgresql+asyncpg://{connection.username}:{connection.password}@{resolved_host}:{port}/{connection.database}"
        elif connection.database_type == DatabaseType.MYSQL:
            return f"mysql+aiomysql://{connection.username}:{connection.password}@{resolved_host}:{port}/{connection.database}"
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
    
    async def get_schema_info(self, connection: DatabaseConnection) -> list:
        """Get database schema information."""
        try:
            # Create a temporary connection for schema exploration
            connection_url = self._build_connection_url(connection)
            test_db = BaseDatabase(connection_url)
            
            if connection.database_type == DatabaseType.POSTGRESQL:
                # Query to get all schemas, tables, and columns for PostgreSQL
                query = text("""
                    SELECT 
                        schemaname as schema_name,
                        tablename as table_name,
                        'table' as table_type
                    FROM pg_tables 
                    WHERE schemaname NOT IN ('information_schema', 'pg_catalog', 'pg_toast')
                    UNION ALL
                    SELECT 
                        schemaname as schema_name,
                        viewname as table_name,
                        'view' as table_type
                    FROM pg_views
                    WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
                    ORDER BY schema_name, table_name
                """)
                
                async for session in test_db.get_session():
                    result = await session.execute(query)
                    rows = result.fetchall()
                    
                    # Get column information
                    column_query = text("""
                        SELECT 
                            c.table_schema,
                            c.table_name,
                            c.column_name,
                            c.data_type,
                            c.is_nullable,
                            c.column_default,
                            CASE WHEN pk.column_name IS NOT NULL THEN true ELSE false END as is_primary,
                            CASE WHEN fk.column_name IS NOT NULL THEN true ELSE false END as is_foreign
                        FROM information_schema.columns c
                        LEFT JOIN (
                            SELECT ku.table_schema, ku.table_name, ku.column_name
                            FROM information_schema.table_constraints tc
                            JOIN information_schema.key_column_usage ku
                            ON tc.constraint_name = ku.constraint_name
                            AND tc.table_schema = ku.table_schema
                            AND tc.table_name = ku.table_name
                            WHERE tc.constraint_type = 'PRIMARY KEY'
                        ) pk ON c.table_schema = pk.table_schema 
                            AND c.table_name = pk.table_name 
                            AND c.column_name = pk.column_name
                        LEFT JOIN (
                            SELECT ku.table_schema, ku.table_name, ku.column_name
                            FROM information_schema.table_constraints tc
                            JOIN information_schema.key_column_usage ku
                            ON tc.constraint_name = ku.constraint_name
                            AND tc.table_schema = ku.table_schema
                            AND tc.table_name = ku.table_name
                            WHERE tc.constraint_type = 'FOREIGN KEY'
                        ) fk ON c.table_schema = fk.table_schema 
                            AND c.table_name = fk.table_name 
                            AND c.column_name = fk.column_name
                        WHERE c.table_schema NOT IN ('information_schema', 'pg_catalog')
                        ORDER BY c.table_schema, c.table_name, c.ordinal_position
                    """)
                    
                    column_result = await session.execute(column_query)
                    column_rows = column_result.fetchall()
                    break
            
            await test_db.close()
            
            # Get row counts for tables
            async for session in test_db.get_session():
                row_count_query = text("""
                    SELECT schemaname, relname, n_live_tup as row_count
                    FROM pg_stat_user_tables 
                    WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
                """)
                row_count_result = await session.execute(row_count_query)
                row_counts = {f"{row[0]}.{row[1]}": row[2] for row in row_count_result.fetchall()}
                break
            
            # Organize data by schema
            schemas = {}
            for row in rows:
                schema_name, table_name, table_type = row
                if schema_name not in schemas:
                    schemas[schema_name] = {
                        'name': schema_name,
                        'tables': {}
                    }
                
                table_key = f"{schema_name}.{table_name}"
                schemas[schema_name]['tables'][table_name] = {
                    'name': table_name,
                    'schema': schema_name,
                    'type': table_type,
                    'columns': [],
                    'rowCount': row_counts.get(table_key, 0)
                }
            
            # Add column information
            for col_row in column_rows:
                schema_name = col_row[0]
                table_name = col_row[1]
                if schema_name in schemas and table_name in schemas[schema_name]['tables']:
                    schemas[schema_name]['tables'][table_name]['columns'].append({
                        'name': col_row[2],
                        'type': col_row[3],
                        'nullable': col_row[4] == 'YES',
                        'defaultValue': col_row[5],
                        'isPrimary': col_row[6],
                        'isForeign': col_row[7]
                    })
            
            # Convert to list format
            schema_list = []
            for schema_name, schema_data in schemas.items():
                schema_list.append({
                    'name': schema_name,
                    'tables': list(schema_data['tables'].values())
                })
            
            return schema_list
            
        except Exception as e:
            logger.error("Failed to get schema info", error=str(e))
            raise DatabaseConnectionError(f"Schema query failed: {str(e)}")
    
    async def get_table_sample_data(self, connection: DatabaseConnection, schema_name: str, table_name: str, limit: int = 5) -> list:
        """Get sample data from a specific table."""
        try:
            # Create a temporary connection for data retrieval
            connection_url = self._build_connection_url(connection)
            test_db = BaseDatabase(connection_url)
            
            # Get sample data
            query = text(f"SELECT * FROM {schema_name}.{table_name} LIMIT {limit}")
            
            async for session in test_db.get_session():
                result = await session.execute(query)
                rows = result.fetchall()
                columns = result.keys()
                break
            
            await test_db.close()
            
            # Convert to list of dictionaries
            sample_data = []
            for row in rows:
                row_dict = {}
                for i, col_name in enumerate(columns):
                    value = row[i]
                    # Convert values to JSON-serializable format
                    if hasattr(value, 'isoformat'):  # datetime objects
                        value = value.isoformat()
                    elif isinstance(value, (bytes, memoryview)):
                        value = str(value)
                    row_dict[col_name] = value
                sample_data.append(row_dict)
            
            return sample_data
            
        except Exception as e:
            logger.error("Failed to get sample data", 
                        table=f"{schema_name}.{table_name}", 
                        error=str(e))
            raise DatabaseConnectionError(f"Sample data query failed: {str(e)}")
    
    async def close_all(self) -> None:
        """Close all customer database connections."""
        for connection_id, db in self._connections.items():
            await db.close()
            logger.info("Closed customer database connection", connection_id=connection_id)
        self._connections.clear()


class CustomerDatabaseService:
    """Service for executing queries on customer databases."""
    
    def __init__(self):
        self.manager = CustomerDatabaseManager()
    
    async def execute_query(self, connection: DatabaseConnection, sql: str, limit: int = 1000) -> Dict:
        """Execute a SQL query on customer database."""
        try:
            # Create a temporary connection for query execution
            connection_url = self.manager._build_connection_url(connection)
            test_db = BaseDatabase(connection_url)
            
            import time
            start_time = time.time()
            
            # Add LIMIT to SELECT queries if not already present
            if sql.strip().upper().startswith('SELECT') and 'LIMIT' not in sql.upper():
                sql = f"{sql.rstrip(';')} LIMIT {limit}"
            
            logger.info("Executing customer query", 
                       sql=sql[:200] if sql else "None",
                       host=connection.host,
                       database=getattr(connection, 'database_name', getattr(connection, 'database', 'unknown')))
            
            async for session in test_db.get_session():
                result = await session.execute(text(sql))
                rows = result.fetchall()
                columns = result.keys() if hasattr(result, 'keys') else []
                break
            
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            
            await test_db.close()
            
            # Convert rows to list of dictionaries
            data = []
            for row in rows:
                row_dict = {}
                for i, col_name in enumerate(columns):
                    value = row[i]
                    # Convert values to JSON-serializable format
                    if hasattr(value, 'isoformat'):  # datetime objects
                        value = value.isoformat()
                    elif isinstance(value, (bytes, memoryview)):
                        value = str(value)
                    elif value is None:
                        value = None
                    else:
                        value = str(value) if not isinstance(value, (int, float, bool)) else value
                    row_dict[col_name] = value
                data.append(row_dict)
            
            logger.info("Query execution successful", 
                       row_count=len(data),
                       execution_time_ms=execution_time)
            
            return {
                'rows': data,
                'columns': list(columns),
                'row_count': len(data),
                'execution_time_ms': execution_time
            }
            
        except Exception as e:
            logger.error("Query execution failed", 
                        sql=sql[:200] if sql else "None",
                        error=str(e))
            raise DatabaseConnectionError(f"Query execution failed: {str(e)}")


# Global instance
customer_db_manager = CustomerDatabaseManager()