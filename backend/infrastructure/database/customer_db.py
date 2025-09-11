from .base import BaseDatabase
from shared.exceptions import DatabaseConnectionError, InvalidConnectionCredentialsError
from shared.constants import DatabaseType
from domain.value_objects.database_connection import DatabaseConnection
from cryptography.fernet import Fernet
from config import settings
from typing import Dict, Optional
from sqlalchemy import text
from decimal import Decimal
import asyncio
import structlog
import os
from monitoring.metrics import DatabaseMetrics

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
        # Special handling for Supabase
        if connection.database_type == DatabaseType.SUPABASE:
            # Supabase provides a PostgreSQL database
            # Extract host and database from the Supabase URL if provided
            if hasattr(connection, 'supabase_url') and connection.supabase_url:
                # Supabase URL format: https://[project-ref].supabase.co
                # Database host format: db.[project-ref].supabase.co
                import re
                match = re.match(r'https://([^.]+)\.supabase\.co', connection.supabase_url)
                if match:
                    project_ref = match.group(1)
                    # Supabase pooler connection for IPv4 support
                    # This pooler host works for all EU-Central-1 projects
                    host = "aws-1-eu-central-1.pooler.supabase.com"
                    port = 5432  # Standard PostgreSQL port for pooler
                    database = "postgres"
                    username = f"postgres.{project_ref}"  # Username includes project ref for routing
                    # Get the database password
                    password = getattr(connection, 'supabase_key', '') or connection.password or ''
                    
                    if not password:
                        logger.error("Supabase key is missing for connection")
                        raise InvalidConnectionCredentialsError("Supabase API key is required")
                    
                    return f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{database}"
            # Fallback to treating it as a regular PostgreSQL connection
            return f"postgresql+asyncpg://{connection.username}:{connection.password}@{connection.host}:{connection.port}/{connection.database}"
        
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
        elif connection.database_type == DatabaseType.MONGODB:
            # MongoDB connections are handled differently
            if hasattr(connection, 'mongodb_connection_string') and connection.mongodb_connection_string:
                return connection.mongodb_connection_string
            raise InvalidConnectionCredentialsError("MongoDB connection string is required")
        else:
            raise InvalidConnectionCredentialsError(
                f"Unsupported database type: {connection.database_type}"
            )
    
    async def test_connection(self, connection: DatabaseConnection) -> bool:
        """Test if connection to customer database is valid."""
        original_host = connection.host
        resolved_host = self._resolve_host(connection.host) if connection.host else None
        
        try:
            connection_url = self._build_connection_url(connection)
            # Mask password in the connection URL for logging
            if connection.password:
                connection_url_masked = connection_url.replace(connection.password, "***")
            elif hasattr(connection, 'supabase_key') and connection.supabase_key:
                connection_url_masked = connection_url.replace(connection.supabase_key, "***")
            else:
                connection_url_masked = connection_url
            
            logger.info("Testing database connection", 
                       original_host=original_host, 
                       resolved_host=resolved_host, 
                       port=connection.port,
                       database=getattr(connection, 'database', None),
                       connection_url_masked=connection_url_masked)
            
            # Use longer timeout for cloud databases like Supabase
            timeout = 60  # 60 seconds for cloud databases
            if hasattr(connection, 'database_type'):
                db_type = str(connection.database_type).lower()
                if 'supabase' not in db_type and 'cloud' not in db_type:
                    timeout = 10  # 10 seconds for local databases
            
            test_db = BaseDatabase(connection_url, timeout=timeout)
            
            # Test connection with timeout
            async with asyncio.timeout(timeout):
                async for session in test_db.get_session():
                    result = await session.execute(text("SELECT 1"))
                    logger.info("Connection test successful", host=resolved_host, port=connection.port)
                    break
            
            await test_db.close()
            return True
            
        except asyncio.TimeoutError as e:
            logger.error("Connection test failed - timeout", 
                        error=f"Timeout after {timeout} seconds: {str(e)}", 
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
            
            # Use longer timeout for cloud databases like Supabase
            timeout = 60  # 60 seconds for cloud databases
            if hasattr(connection, 'database_type'):
                db_type = str(connection.database_type).lower()
                if 'supabase' not in db_type and 'cloud' not in db_type:
                    timeout = 10  # 10 seconds for local databases
            
            db = BaseDatabase(connection_url, timeout=timeout)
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
            schemas = {}
            row_counts = {}
            column_rows = []
            rows = []
            
            if connection.database_type in [DatabaseType.POSTGRESQL, DatabaseType.SUPABASE]:
                # Create a temporary connection for schema exploration
                connection_url = self._build_connection_url(connection)
                test_db = BaseDatabase(connection_url)
                
                # Query to get all schemas, tables, and columns for PostgreSQL/Supabase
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
                    
                    # Get actual row counts for tables and views
                    row_counts = {}
                    for row in rows:
                        schema_name, table_name, table_type = row
                        try:
                            # Use proper escaping for identifiers
                            count_query = text(f'SELECT COUNT(*) FROM "{schema_name}"."{table_name}"')
                            count_result = await session.execute(count_query)
                            count = count_result.scalar()
                            row_counts[f"{schema_name}.{table_name}"] = count if count is not None else 0
                        except Exception as e:
                            # If count fails (e.g., for complex views), default to 0
                            logger.debug(f"Could not count rows for {schema_name}.{table_name}: {str(e)}")
                            row_counts[f"{schema_name}.{table_name}"] = 0
                    break
                
                await test_db.close()
                
            elif connection.database_type == DatabaseType.MYSQL:
                # Create a temporary connection for schema exploration
                connection_url = self._build_connection_url(connection)
                test_db = BaseDatabase(connection_url)
                
                # Query to get all tables for MySQL
                query = text("""
                    SELECT 
                        TABLE_SCHEMA as schema_name,
                        TABLE_NAME as table_name,
                        CASE 
                            WHEN TABLE_TYPE = 'BASE TABLE' THEN 'table'
                            WHEN TABLE_TYPE = 'VIEW' THEN 'view'
                            ELSE LOWER(TABLE_TYPE)
                        END as table_type
                    FROM information_schema.tables
                    WHERE TABLE_SCHEMA NOT IN ('information_schema', 'mysql', 'performance_schema', 'sys')
                    ORDER BY TABLE_SCHEMA, TABLE_NAME
                """)
                
                async for session in test_db.get_session():
                    result = await session.execute(query)
                    rows = result.fetchall()
                    
                    # Get column information for MySQL
                    column_query = text("""
                        SELECT 
                            c.TABLE_SCHEMA,
                            c.TABLE_NAME,
                            c.COLUMN_NAME,
                            c.DATA_TYPE,
                            c.IS_NULLABLE,
                            c.COLUMN_DEFAULT,
                            IF(c.COLUMN_KEY = 'PRI', true, false) as is_primary,
                            IF(c.COLUMN_KEY = 'MUL', true, false) as is_foreign
                        FROM information_schema.columns c
                        WHERE c.TABLE_SCHEMA NOT IN ('information_schema', 'mysql', 'performance_schema', 'sys')
                        ORDER BY c.TABLE_SCHEMA, c.TABLE_NAME, c.ORDINAL_POSITION
                    """)
                    
                    column_result = await session.execute(column_query)
                    column_rows = column_result.fetchall()
                    
                    # Get actual row counts for MySQL tables and views
                    row_counts = {}
                    for row in rows:
                        schema_name, table_name, table_type = row
                        try:
                            count_query = text(f"SELECT COUNT(*) FROM `{schema_name}`.`{table_name}`")
                            count_result = await session.execute(count_query)
                            count = count_result.scalar()
                            row_counts[f"{schema_name}.{table_name}"] = count
                        except Exception as e:
                            # If count fails (e.g., for complex views), default to 0
                            logger.debug(f"Could not count rows for {schema_name}.{table_name}: {str(e)}")
                            row_counts[f"{schema_name}.{table_name}"] = 0
                    break
                
                await test_db.close()
                
            elif connection.database_type == DatabaseType.MONGODB:
                # MongoDB doesn't use SQL, return collections as tables
                import motor.motor_asyncio
                
                if connection.mongodb_connection_string:
                    client = motor.motor_asyncio.AsyncIOMotorClient(connection.mongodb_connection_string)
                else:
                    # Build connection string from parts
                    auth_db = connection.mongodb_auth_database or 'admin'
                    connection_string = f"mongodb://{connection.username}:{connection.password}@{connection.host}:{connection.port}/{auth_db}"
                    client = motor.motor_asyncio.AsyncIOMotorClient(connection_string)
                
                db = client[connection.database]
                
                # Get all collections
                collection_names = await db.list_collection_names()
                
                # Use database name as schema for MongoDB
                schema_name = connection.database
                rows = [(schema_name, coll_name, 'collection') for coll_name in collection_names]
                
                # Get sample document from each collection to infer schema
                for coll_name in collection_names:
                    collection = db[coll_name]
                    sample_doc = await collection.find_one()
                    doc_count = await collection.count_documents({})
                    row_counts[f"{schema_name}.{coll_name}"] = doc_count
                    
                    if sample_doc:
                        # Extract field information from sample document
                        for field_name, field_value in sample_doc.items():
                            # Determine field type
                            if isinstance(field_value, bool):
                                field_type = 'boolean'
                            elif isinstance(field_value, int):
                                field_type = 'integer'
                            elif isinstance(field_value, float):
                                field_type = 'double'
                            elif isinstance(field_value, str):
                                field_type = 'string'
                            elif isinstance(field_value, dict):
                                field_type = 'object'
                            elif isinstance(field_value, list):
                                field_type = 'array'
                            else:
                                field_type = str(type(field_value).__name__)
                            
                            column_rows.append((
                                schema_name,
                                coll_name,
                                field_name,
                                field_type,
                                'YES',  # MongoDB fields are always nullable
                                None,   # No default values in MongoDB
                                field_name == '_id',  # _id is primary key
                                False   # Foreign keys not explicit in MongoDB
                            ))
                
                client.close()
                
            elif connection.database_type == DatabaseType.EXCEL:
                # Excel doesn't have a traditional schema, return sheets as tables
                # This would need actual Excel file reading logic
                schema_name = 'Excel'
                # For now, return empty schema for Excel
                rows = []
                column_rows = []
                logger.info("Excel schema retrieval not yet implemented")
            
            else:
                # Unknown database type
                logger.warning(f"Schema retrieval not implemented for {connection.database_type}")
                return []
            
            # Organize data by schema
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
            sample_data = []
            
            if connection.database_type in [DatabaseType.POSTGRESQL, DatabaseType.SUPABASE, DatabaseType.MYSQL]:
                # SQL databases use similar query pattern
                connection_url = self._build_connection_url(connection)
                test_db = BaseDatabase(connection_url)
                
                # Build appropriate query based on database type
                if connection.database_type == DatabaseType.MYSQL:
                    # MySQL uses backticks for identifiers
                    query = text(f"SELECT * FROM `{schema_name}`.`{table_name}` LIMIT {limit}")
                else:
                    # PostgreSQL/Supabase use double quotes or no quotes
                    query = text(f"SELECT * FROM {schema_name}.{table_name} LIMIT {limit}")
                
                async for session in test_db.get_session():
                    result = await session.execute(query)
                    rows = result.fetchall()
                    columns = result.keys()
                    break
                
                await test_db.close()
                
                # Convert to list of dictionaries
                for row in rows:
                    row_dict = {}
                    for i, col_name in enumerate(columns):
                        value = row[i]
                        # Convert values to JSON-serializable format
                        if hasattr(value, 'isoformat'):  # datetime objects
                            value = value.isoformat()
                        elif isinstance(value, (bytes, memoryview)):
                            value = str(value)
                        elif isinstance(value, Decimal):
                            value = float(value)
                        elif value is None:
                            value = None
                        else:
                            value = value if isinstance(value, (int, float, bool, str)) else str(value)
                        row_dict[col_name] = value
                    sample_data.append(row_dict)
                    
            elif connection.database_type == DatabaseType.MONGODB:
                # MongoDB sample data
                import motor.motor_asyncio
                
                if connection.mongodb_connection_string:
                    client = motor.motor_asyncio.AsyncIOMotorClient(connection.mongodb_connection_string)
                else:
                    auth_db = connection.mongodb_auth_database or 'admin'
                    connection_string = f"mongodb://{connection.username}:{connection.password}@{connection.host}:{connection.port}/{auth_db}"
                    client = motor.motor_asyncio.AsyncIOMotorClient(connection_string)
                
                db = client[connection.database or schema_name]
                collection = db[table_name]
                
                # Get sample documents
                cursor = collection.find().limit(limit)
                async for document in cursor:
                    # Convert ObjectId and other MongoDB types to strings
                    doc_dict = {}
                    for key, value in document.items():
                        if hasattr(value, '__str__'):
                            doc_dict[key] = str(value)
                        else:
                            doc_dict[key] = value
                    sample_data.append(doc_dict)
                
                client.close()
                
            elif connection.database_type == DatabaseType.EXCEL:
                # Excel sample data would need actual file reading
                logger.warning("Excel sample data retrieval not yet implemented")
                sample_data = []
            
            else:
                logger.warning(f"Sample data retrieval not implemented for {connection.database_type}")
                sample_data = []
            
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
            
            # Use longer timeout for cloud databases like Supabase
            timeout = 60  # 60 seconds (1 minute) for all databases
            if hasattr(connection, 'database_type'):
                db_type = str(connection.database_type).lower()
                if 'supabase' in db_type or 'cloud' in db_type:
                    timeout = 60  # Ensure full minute for cloud databases
            
            test_db = BaseDatabase(connection_url, timeout=timeout)
            
            import time
            start_time = time.time()
            
            # Add LIMIT to SELECT queries if not already present
            sql_upper = sql.upper()
            sql_stripped = sql.strip()
            
            # Check if it's a SELECT query and doesn't already have LIMIT
            if sql_upper.lstrip().startswith('SELECT') and 'LIMIT' not in sql_upper:
                # Remove trailing semicolon if present
                if sql_stripped.endswith(';'):
                    sql_without_semicolon = sql_stripped[:-1].rstrip()
                else:
                    sql_without_semicolon = sql_stripped
                
                # Add LIMIT clause
                sql = f"{sql_without_semicolon} LIMIT {limit}"
            else:
                # Keep the original SQL
                sql = sql_stripped
            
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
            
            # Record database metrics
            operation = "SELECT" if sql_upper.lstrip().startswith('SELECT') else "OTHER"
            DatabaseMetrics.record_query(
                operation=operation,
                table="customer_db",  # You might want to parse the table name from SQL
                duration=execution_time / 1000,  # Convert back to seconds for metrics
                success=True
            )
            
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
            error_msg = str(e)
            logger.error("Query execution failed", 
                        sql=sql[:500] if sql else "None",  # Log more of the SQL for debugging
                        error=error_msg,
                        error_type=type(e).__name__)
            
            # Record failed database metrics
            operation = "SELECT" if sql.upper().lstrip().startswith('SELECT') else "OTHER"
            DatabaseMetrics.record_query(
                operation=operation,
                table="customer_db",
                duration=(time.time() - start_time),
                success=False
            )
            
            # Provide more specific error messages
            if "syntax error" in error_msg.lower() and "LIMIT" in error_msg:
                raise DatabaseConnectionError(f"SQL syntax error near LIMIT clause. Original error: {error_msg}")
            elif "syntax error" in error_msg.lower():
                raise DatabaseConnectionError(f"SQL syntax error: {error_msg}")
            else:
                raise DatabaseConnectionError(f"Query execution failed: {error_msg}")


# Global instance
customer_db_manager = CustomerDatabaseManager()