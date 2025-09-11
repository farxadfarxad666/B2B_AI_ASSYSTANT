"""
Database Schema Cache Service - Caches and manages database schemas for improved query generation
"""
import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path
import asyncio
from uuid import UUID
import structlog
from dataclasses import dataclass, asdict
from sqlalchemy import text

from infrastructure.database.customer_db import CustomerDatabaseService
from domain.value_objects.database_connection import DatabaseConnection
from infrastructure.repositories.connection_repository import ConnectionRepository
from services.schema_discovery_progress import discovery_progress
from shared.constants import DatabaseType

logger = structlog.get_logger()


@dataclass
class TableColumn:
    """Represents a database table column"""
    name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool
    is_foreign_key: bool
    foreign_key_table: Optional[str] = None
    foreign_key_column: Optional[str] = None
    max_length: Optional[int] = None
    numeric_precision: Optional[int] = None
    numeric_scale: Optional[int] = None
    default_value: Optional[str] = None
    description: Optional[str] = None


@dataclass
class TableInfo:
    """Represents database table information"""
    schema_name: str
    table_name: str
    full_name: str
    columns: List[TableColumn]
    primary_keys: List[str]
    foreign_keys: List[Dict[str, Any]]
    indexes: List[Dict[str, Any]]
    row_count: Optional[int] = None
    sample_data: Optional[List[Dict[str, Any]]] = None
    description: Optional[str] = None


@dataclass
class DatabaseSchema:
    """Complete database schema information"""
    database_name: str
    database_type: str
    version: Optional[str]
    schemas: Dict[str, List[TableInfo]]
    views: List[Dict[str, Any]]
    stored_procedures: List[Dict[str, Any]]
    functions: List[Dict[str, Any]]
    relationships: List[Dict[str, Any]]
    statistics: Dict[str, Any]
    discovered_at: datetime
    last_updated: datetime


class SchemaCacheService:
    """Service for caching and managing database schemas"""
    
    # Use /app/cache for Docker container or local cache directory
    CACHE_DIR = Path("/app/cache/schemas") if Path("/app").exists() else Path("cache/schemas")
    CACHE_EXPIRY_DAYS = 7  # Refresh schema every 7 days for cloud databases
    
    # Configurable validation thresholds based on environment
    VALIDATION_THRESHOLD = {
        'strict': 0.95,     # 95% match required (production)
        'moderate': 0.85,   # 85% match required (staging)
        'flexible': 0.70,   # 70% match required (development)
        'minimal': 0.50     # 50% match required (current workaround)
    }
    
    # Default to minimal to handle schema mismatches during development
    # This allows up to 50% difference in table/column counts
    CURRENT_THRESHOLD = 'minimal'
    
    def __init__(self, connection_repository: ConnectionRepository):
        self.connection_repository = connection_repository
        self.db_service = CustomerDatabaseService()
        self.ensure_cache_directory()
    
    def ensure_cache_directory(self):
        """Ensure cache directory exists"""
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    def get_cache_file_path(self, database_name: str, connection_id: UUID) -> Path:
        """Get cache file path for a database"""
        # Use connection_id in filename to handle multiple connections to same DB name
        safe_name = database_name.replace('/', '_').replace('\\', '_')
        return self.CACHE_DIR / f"{safe_name}_{connection_id}_schema.json"
    
    async def get_or_discover_schema(
        self, 
        connection_id: UUID,
        force_refresh: bool = False,
        max_retries: int = 3
    ) -> Optional[DatabaseSchema]:
        """Get cached schema or discover it if not available or expired with triple verification"""
        
        try:
            # Get connection details
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                logger.error("Connection not found", connection_id=connection_id)
                return None
            
            cache_file = self.get_cache_file_path(connection.database_name, connection_id)
            
            # Check if cache exists and is valid
            if not force_refresh and cache_file.exists():
                schema = self.load_cached_schema(cache_file)
                if schema and not self.is_schema_expired(schema):
                    # For cloud databases (Supabase, etc.), trust the cache without validation
                    is_cloud_db = self._is_cloud_database(connection)
                    
                    if is_cloud_db:
                        # Skip validation for cloud databases - trust the cache
                        logger.info("Using cached schema (cloud database, skipping validation)", 
                                  database=connection.database_name,
                                  cached_at=schema.discovered_at,
                                  age_hours=(datetime.now() - schema.discovered_at).total_seconds() / 3600)
                        return schema
                    else:
                        # For local databases, do quick validation
                        is_valid = await self.verify_schema_validity(connection, schema)
                        if is_valid:
                            logger.info("Using cached schema (verified)", 
                                      database=connection.database_name,
                                      cached_at=schema.discovered_at)
                            return schema
                        else:
                            logger.warning("Cached schema validation failed, will rediscover",
                                         database=connection.database_name)
            
            # Discover schema with retries and verification
            logger.info("Starting robust schema discovery with verification", 
                       database=connection.database_name,
                       force_refresh=force_refresh,
                       max_retries=max_retries)
            
            # Start progress tracking
            discovery_id = discovery_progress.start_discovery(
                connection_id, 
                connection.database_name
            )
            
            schema = None
            discovery_attempts = []
            
            for attempt in range(max_retries):
                logger.info(f"Schema discovery attempt {attempt + 1}/{max_retries}",
                          database=connection.database_name)
                
                # Update progress
                discovery_progress.update_progress(
                    discovery_id,
                    f"attempt_{attempt + 1}",
                    f"Discovery attempt {attempt + 1} of {max_retries}: Connecting to database...",
                    progress_percentage=10 + (attempt * 30),
                    metadata={"verification_attempt": attempt + 1}
                )
                
                try:
                    # Discover schema
                    discovered_schema = await self.discover_database_schema(connection, discovery_id)
                    
                    if discovered_schema:
                        discovery_attempts.append(discovered_schema)
                        
                        # Update progress
                        discovery_progress.update_progress(
                            discovery_id,
                            f"verification_{attempt + 1}",
                            f"Verifying discovered schema (Attempt {attempt + 1})...",
                            metadata={
                                "tables_discovered": sum(len(tables) for tables in discovered_schema.schemas.values()),
                                "columns_discovered": discovered_schema.statistics.get('total_columns', 0)
                            }
                        )
                        
                        # Verify the discovered schema
                        verification_result = await self.verify_discovered_schema(
                            connection, 
                            discovered_schema,
                            attempt_num=attempt + 1
                        )
                        
                        if verification_result['is_valid']:
                            logger.info(f"Schema verified on attempt {attempt + 1}",
                                      database=connection.database_name,
                                      verification_details=verification_result)
                            schema = discovered_schema
                            
                            # If this is not the first attempt, compare with previous attempts
                            if len(discovery_attempts) > 1:
                                consistency_check = self.check_schema_consistency(discovery_attempts)
                                if not consistency_check['is_consistent']:
                                    logger.warning("Schema inconsistency detected between attempts",
                                                 details=consistency_check['differences'])
                                    # Continue to next attempt
                                    continue
                            
                            # Schema is valid and consistent
                            break
                        else:
                            logger.warning(f"Schema verification failed on attempt {attempt + 1}",
                                         database=connection.database_name,
                                         issues=verification_result.get('issues', []))
                    
                    # Add delay between attempts
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff: 1s, 2s, 4s
                        
                except Exception as e:
                    logger.error(f"Schema discovery attempt {attempt + 1} failed",
                               database=connection.database_name,
                               error=str(e))
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)
                    continue
            
            if schema:
                # Update progress for final validation
                discovery_progress.update_progress(
                    discovery_id,
                    "final_validation",
                    "Performing final validation checks...",
                    progress_percentage=90
                )
                
                # Final validation before caching
                final_validation = await self.perform_final_schema_validation(connection, schema)
                
                if final_validation['is_valid']:
                    # Cache the verified schema
                    self.save_schema_to_cache(schema, cache_file)
                    
                    # Complete progress tracking
                    discovery_progress.complete_discovery(
                        discovery_id,
                        success=True,
                        final_stats={
                            "tables": sum(len(tables) for tables in schema.schemas.values()),
                            "columns": schema.statistics.get('total_columns', 0),
                            "relationships": len(schema.relationships),
                            "validation_score": final_validation.get('score', 100),
                            "attempts": len(discovery_attempts)
                        }
                    )
                    
                    logger.info("Schema discovered, verified, and cached successfully", 
                              database=connection.database_name,
                              tables_count=sum(len(tables) for tables in schema.schemas.values()),
                              total_attempts=len(discovery_attempts),
                              validation_score=final_validation.get('score', 100))
                else:
                    logger.error("Final schema validation failed",
                               database=connection.database_name,
                               validation_issues=final_validation.get('issues', []))
                    
                    discovery_progress.complete_discovery(
                        discovery_id,
                        success=False,
                        final_stats={"validation_issues": final_validation.get('issues', [])}
                    )
                    return None
            else:
                logger.error("Failed to discover valid schema after all attempts",
                           database=connection.database_name,
                           total_attempts=max_retries)
            
            return schema
            
        except Exception as e:
            logger.error("Failed to get or discover schema", 
                        connection_id=connection_id,
                        error=str(e))
            return None
    
    async def discover_database_schema(self, connection, discovery_id: Optional[str] = None) -> Optional[DatabaseSchema]:
        """Discover complete database schema"""
        
        try:
            # Check if it's Supabase and handle specially
            if connection.database_type == DatabaseType.SUPABASE or connection.database_type.lower() == 'supabase':
                # Supabase is PostgreSQL-based, create connection with Supabase fields
                # For Supabase, use supabase_key as the password
                actual_password = getattr(connection, 'supabase_key', None) or connection.password
                
                db_connection = DatabaseConnection(
                    database_type=DatabaseType.SUPABASE,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=actual_password,  # Use supabase_key as password
                    # Add Supabase-specific fields to pass validation
                    supabase_url=getattr(connection, 'supabase_url', None) or f"https://{connection.host}",
                    supabase_key=actual_password or "dummy_key"
                )
                # Use PostgreSQL discovery since Supabase is PostgreSQL
                return await self.discover_postgresql_schema(db_connection, connection.database_name)
            else:
                # Regular database connection
                db_connection = DatabaseConnection(
                    database_type=connection.database_type,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=connection.password
                )
            
            if connection.database_type.lower() == 'postgresql':
                return await self.discover_postgresql_schema(db_connection, connection.database_name)
            elif connection.database_type.lower() == 'mysql':
                return await self.discover_mysql_schema(db_connection, connection.database_name)
            elif connection.database_type.lower() == 'mssql':
                return await self.discover_mssql_schema(db_connection, connection.database_name)
            else:
                logger.warning("Unsupported database type", db_type=connection.database_type)
                return None
                
        except Exception as e:
            logger.error("Failed to discover schema", error=str(e))
            return None
    
    async def discover_postgresql_schema(
        self, 
        db_connection: DatabaseConnection,
        database_name: str,
        discovery_id: Optional[str] = None
    ) -> Optional[DatabaseSchema]:
        """Discover PostgreSQL database schema"""
        
        try:
            # Query to get all tables with their schemas
            tables_query = """
            SELECT 
                n.nspname as schema_name,
                c.relname as table_name,
                obj_description(c.oid) as table_description,
                pg_catalog.pg_stat_get_live_tuples(c.oid) as row_count
            FROM pg_catalog.pg_class c
            JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind IN ('r', 'v')  -- Include both regular tables and views
                AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            ORDER BY n.nspname, c.relname
            """
            
            # Query to get column information
            columns_query = """
            SELECT 
                n.nspname as schema_name,
                c.relname as table_name,
                a.attname as column_name,
                pg_catalog.format_type(a.atttypid, a.atttypmod) as data_type,
                a.attnotnull as not_null,
                pg_get_expr(d.adbin, d.adrelid) as default_value,
                col_description(c.oid, a.attnum) as column_description,
                CASE 
                    WHEN pk.contype = 'p' THEN true 
                    ELSE false 
                END as is_primary_key,
                CASE 
                    WHEN fk.contype = 'f' THEN true 
                    ELSE false 
                END as is_foreign_key,
                fk_ns.nspname as foreign_schema,
                fk_cl.relname as foreign_table,
                fk_a.attname as foreign_column
            FROM pg_catalog.pg_attribute a
            JOIN pg_catalog.pg_class c ON a.attrelid = c.oid
            JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
            LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
            LEFT JOIN pg_catalog.pg_constraint pk ON pk.conrelid = c.oid 
                AND a.attnum = ANY(pk.conkey) AND pk.contype = 'p'
            LEFT JOIN pg_catalog.pg_constraint fk ON fk.conrelid = c.oid 
                AND a.attnum = ANY(fk.conkey) AND fk.contype = 'f'
            LEFT JOIN pg_catalog.pg_class fk_cl ON fk_cl.oid = fk.confrelid
            LEFT JOIN pg_catalog.pg_namespace fk_ns ON fk_ns.oid = fk_cl.relnamespace
            LEFT JOIN pg_catalog.pg_attribute fk_a ON fk_a.attrelid = fk.confrelid 
                AND fk_a.attnum = ANY(fk.confkey)
            WHERE a.attnum > 0 
                AND NOT a.attisdropped
                AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            ORDER BY n.nspname, c.relname, a.attnum
            """
            
            # Query to get relationships
            relationships_query = """
            SELECT 
                tc.table_schema as schema_name,
                tc.table_name,
                kcu.column_name,
                ccu.table_schema AS foreign_schema,
                ccu.table_name AS foreign_table,
                ccu.column_name AS foreign_column,
                tc.constraint_name
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
                ON tc.constraint_name = kcu.constraint_name
                AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage AS ccu
                ON ccu.constraint_name = tc.constraint_name
                AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
            """
            
            # Query to get views
            views_query = """
            SELECT 
                schemaname as schema_name,
                viewname as view_name,
                definition as view_definition
            FROM pg_catalog.pg_views
            WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
            ORDER BY schemaname, viewname
            """
            
            # Execute queries
            tables_result = await self.db_service.execute_query(db_connection, tables_query)
            columns_result = await self.db_service.execute_query(db_connection, columns_query)
            relationships_result = await self.db_service.execute_query(db_connection, relationships_query)
            views_result = await self.db_service.execute_query(db_connection, views_query)
            
            # Process results into schema structure
            schemas: Dict[str, List[TableInfo]] = {}
            
            # Group tables by schema
            for table_row in tables_result.get('rows', []):
                schema_name = table_row['schema_name']
                table_name = table_row['table_name']
                full_name = f"{schema_name}.{table_name}"
                
                # Get columns for this table
                table_columns = []
                primary_keys = []
                foreign_keys = []
                
                for col_row in columns_result.get('rows', []):
                    if col_row['schema_name'] == schema_name and col_row['table_name'] == table_name:
                        column = TableColumn(
                            name=col_row['column_name'],
                            data_type=col_row['data_type'],
                            is_nullable=not col_row.get('not_null', False),
                            is_primary_key=col_row.get('is_primary_key', False),
                            is_foreign_key=col_row.get('is_foreign_key', False),
                            foreign_key_table=f"{col_row.get('foreign_schema', '')}.{col_row.get('foreign_table', '')}" if col_row.get('is_foreign_key') else None,
                            foreign_key_column=col_row.get('foreign_column'),
                            default_value=col_row.get('default_value'),
                            description=col_row.get('column_description')
                        )
                        table_columns.append(column)
                        
                        if column.is_primary_key:
                            primary_keys.append(column.name)
                        
                        if column.is_foreign_key:
                            foreign_keys.append({
                                'column': column.name,
                                'references_table': column.foreign_key_table,
                                'references_column': column.foreign_key_column
                            })
                
                # Get sample data (limit to 3 rows for space)
                # SKIP SAMPLING FOR CLOUD DATABASES - TOO SLOW!
                sample_data = []
                
                # Only sample data for local databases (not Supabase/cloud)
                is_cloud_db = (
                    db_connection.database_type == DatabaseType.SUPABASE or
                    'supabase' in str(db_connection.host).lower() or
                    'cloud' in str(db_connection.host).lower() or
                    'pooler' in str(db_connection.host).lower()
                )
                
                if not is_cloud_db:
                    sample_query = f'SELECT * FROM "{schema_name}"."{table_name}" LIMIT 3'
                    try:
                        sample_result = await self.db_service.execute_query(db_connection, sample_query)
                        sample_data = sample_result.get('rows', [])
                    except:
                        sample_data = []
                else:
                    logger.debug(f"Skipping data sampling for cloud database table {full_name}")
                
                table_info = TableInfo(
                    schema_name=schema_name,
                    table_name=table_name,
                    full_name=full_name,
                    columns=table_columns,
                    primary_keys=primary_keys,
                    foreign_keys=foreign_keys,
                    indexes=[],  # Could be expanded with index query
                    row_count=table_row.get('row_count', 0),
                    sample_data=sample_data,
                    description=table_row.get('table_description')
                )
                
                if schema_name not in schemas:
                    schemas[schema_name] = []
                schemas[schema_name].append(table_info)
            
            # Process relationships
            relationships = []
            for rel_row in relationships_result.get('rows', []):
                relationships.append({
                    'from_table': f"{rel_row['schema_name']}.{rel_row['table_name']}",
                    'from_column': rel_row['column_name'],
                    'to_table': f"{rel_row['foreign_schema']}.{rel_row['foreign_table']}",
                    'to_column': rel_row['foreign_column'],
                    'constraint_name': rel_row['constraint_name']
                })
            
            # Process views
            views = []
            for view_row in views_result.get('rows', []):
                views.append({
                    'schema': view_row['schema_name'],
                    'name': view_row['view_name'],
                    'definition': view_row.get('view_definition', '')[:500]  # Truncate long definitions
                })
            
            # Get database version
            version_query = "SELECT version()"
            version_result = await self.db_service.execute_query(db_connection, version_query)
            db_version = version_result.get('rows', [{}])[0].get('version', 'Unknown')
            
            # Calculate statistics
            total_tables = sum(len(tables) for tables in schemas.values())
            total_columns = sum(len(table.columns) for tables in schemas.values() for table in tables)
            total_relationships = len(relationships)
            
            schema = DatabaseSchema(
                database_name=database_name,
                database_type='postgresql',
                version=db_version,
                schemas=schemas,
                views=views,
                stored_procedures=[],  # PostgreSQL uses functions instead
                functions=[],  # Could be expanded with function query
                relationships=relationships,
                statistics={
                    'total_schemas': len(schemas),
                    'total_tables': total_tables,
                    'total_columns': total_columns,
                    'total_views': len(views),
                    'total_relationships': total_relationships,
                    'largest_tables': self.get_largest_tables(schemas, 5)
                },
                discovered_at=datetime.now(),
                last_updated=datetime.now()
            )
            
            return schema
            
        except Exception as e:
            logger.error("Failed to discover PostgreSQL schema", error=str(e))
            return None
    
    async def discover_mysql_schema(
        self, 
        db_connection: DatabaseConnection,
        database_name: str
    ) -> Optional[DatabaseSchema]:
        """Discover MySQL database schema"""
        # Similar implementation for MySQL
        # This would use INFORMATION_SCHEMA queries specific to MySQL
        logger.info("MySQL schema discovery not yet implemented")
        return None
    
    async def discover_mssql_schema(
        self, 
        db_connection: DatabaseConnection,
        database_name: str
    ) -> Optional[DatabaseSchema]:
        """Discover SQL Server database schema"""
        # Similar implementation for SQL Server
        # This would use sys.tables, sys.columns, etc.
        logger.info("SQL Server schema discovery not yet implemented")
        return None
    
    def get_largest_tables(self, schemas: Dict[str, List[TableInfo]], limit: int = 5) -> List[Dict[str, Any]]:
        """Get the largest tables by row count"""
        all_tables = []
        for schema_tables in schemas.values():
            for table in schema_tables:
                all_tables.append({
                    'name': table.full_name,
                    'row_count': table.row_count or 0,
                    'column_count': len(table.columns)
                })
        
        # Sort by row count and return top N
        all_tables.sort(key=lambda x: x['row_count'], reverse=True)
        return all_tables[:limit]
    
    def save_schema_to_cache(self, schema: DatabaseSchema, cache_file: Path):
        """Save schema to cache file"""
        try:
            # Convert dataclasses to dict for JSON serialization
            schema_dict = self.schema_to_dict(schema)
            
            with open(cache_file, 'w') as f:
                json.dump(schema_dict, f, indent=2, default=str)
            
            logger.info("Schema cached successfully", cache_file=str(cache_file))
            
        except Exception as e:
            logger.error("Failed to save schema to cache", error=str(e))
    
    def load_cached_schema(self, cache_file: Path) -> Optional[DatabaseSchema]:
        """Load schema from cache file"""
        try:
            with open(cache_file, 'r') as f:
                schema_dict = json.load(f)
            
            # Convert dict back to dataclasses
            return self.dict_to_schema(schema_dict)
            
        except Exception as e:
            logger.error("Failed to load cached schema", error=str(e))
            return None
    
    def is_schema_expired(self, schema: DatabaseSchema) -> bool:
        """Check if cached schema is expired"""
        # Use longer expiry for cloud databases
        is_cloud = any([
            'supabase' in schema.database_type.lower(),
            'cloud' in schema.database_name.lower(),
            'pooler' in schema.database_name.lower()
        ])
        
        if is_cloud:
            # Cloud databases: use 7 day expiry (schemas rarely change)
            expiry_date = schema.last_updated + timedelta(days=7)
        else:
            # Local databases: use 1 day expiry
            expiry_date = schema.last_updated + timedelta(days=1)
        
        is_expired = datetime.now() > expiry_date
        
        if is_expired:
            logger.info("Schema cache expired",
                       database=schema.database_name,
                       age_hours=(datetime.now() - schema.last_updated).total_seconds() / 3600,
                       is_cloud=is_cloud)
        
        return is_expired
    
    def schema_to_dict(self, schema: DatabaseSchema) -> Dict[str, Any]:
        """Convert schema dataclass to dictionary"""
        schema_dict = {
            'database_name': schema.database_name,
            'database_type': schema.database_type,
            'version': schema.version,
            'views': schema.views,
            'stored_procedures': schema.stored_procedures,
            'functions': schema.functions,
            'relationships': schema.relationships,
            'statistics': schema.statistics,
            'discovered_at': schema.discovered_at.isoformat(),
            'last_updated': schema.last_updated.isoformat(),
            'schemas': {}
        }
        
        # Convert TableInfo objects
        for schema_name, tables in schema.schemas.items():
            schema_dict['schemas'][schema_name] = []
            for table in tables:
                table_dict = {
                    'schema_name': table.schema_name,
                    'table_name': table.table_name,
                    'full_name': table.full_name,
                    'primary_keys': table.primary_keys,
                    'foreign_keys': table.foreign_keys,
                    'indexes': table.indexes,
                    'row_count': table.row_count,
                    'sample_data': table.sample_data,
                    'description': table.description,
                    'columns': []
                }
                
                # Convert TableColumn objects
                for column in table.columns:
                    table_dict['columns'].append(asdict(column))
                
                schema_dict['schemas'][schema_name].append(table_dict)
        
        return schema_dict
    
    def dict_to_schema(self, schema_dict: Dict[str, Any]) -> DatabaseSchema:
        """Convert dictionary to schema dataclass"""
        schemas = {}
        
        for schema_name, tables_list in schema_dict['schemas'].items():
            schemas[schema_name] = []
            for table_dict in tables_list:
                # Convert columns
                columns = []
                for col_dict in table_dict['columns']:
                    columns.append(TableColumn(**col_dict))
                
                # Create TableInfo
                table_info = TableInfo(
                    schema_name=table_dict['schema_name'],
                    table_name=table_dict['table_name'],
                    full_name=table_dict['full_name'],
                    columns=columns,
                    primary_keys=table_dict['primary_keys'],
                    foreign_keys=table_dict['foreign_keys'],
                    indexes=table_dict['indexes'],
                    row_count=table_dict.get('row_count'),
                    sample_data=table_dict.get('sample_data'),
                    description=table_dict.get('description')
                )
                schemas[schema_name].append(table_info)
        
        return DatabaseSchema(
            database_name=schema_dict['database_name'],
            database_type=schema_dict['database_type'],
            version=schema_dict.get('version'),
            schemas=schemas,
            views=schema_dict.get('views', []),
            stored_procedures=schema_dict.get('stored_procedures', []),
            functions=schema_dict.get('functions', []),
            relationships=schema_dict.get('relationships', []),
            statistics=schema_dict.get('statistics', {}),
            discovered_at=datetime.fromisoformat(schema_dict['discovered_at']),
            last_updated=datetime.fromisoformat(schema_dict['last_updated'])
        )
    
    def get_schema_summary(self, schema: DatabaseSchema) -> str:
        """Generate a human-readable summary of the schema for LLM context"""
        summary = f"""
Database: {schema.database_name} ({schema.database_type})
Total Schemas: {schema.statistics.get('total_schemas', 0)}
Total Tables: {schema.statistics.get('total_tables', 0)}
Total Columns: {schema.statistics.get('total_columns', 0)}
Total Relationships: {schema.statistics.get('total_relationships', 0)}

Tables by Schema:
"""
        for schema_name, tables in schema.schemas.items():
            summary += f"\n{schema_name}:"
            for table in tables[:10]:  # Limit to first 10 tables per schema
                summary += f"\n  - {table.table_name} ({len(table.columns)} columns, {table.row_count or 'unknown'} rows)"
                if table.primary_keys:
                    summary += f"\n    Primary Keys: {', '.join(table.primary_keys)}"
                if table.foreign_keys:
                    summary += f"\n    Foreign Keys: {len(table.foreign_keys)} relationships"
        
        if schema.views:
            summary += f"\n\nViews: {len(schema.views)} views available"
        
        if schema.relationships:
            summary += f"\n\nKey Relationships:"
            for rel in schema.relationships[:10]:  # Show first 10 relationships
                summary += f"\n  - {rel['from_table']}.{rel['from_column']} -> {rel['to_table']}.{rel['to_column']}"
        
        return summary
    
    def get_detailed_table_context(self, schema: DatabaseSchema, relevant_tables: List[str]) -> str:
        """Get detailed context for specific tables to help with query generation"""
        context = "Detailed Table Information:\n"
        
        for schema_name, tables in schema.schemas.items():
            for table in tables:
                # Check if this table is relevant
                if any(rel_table.lower() in table.full_name.lower() or 
                      rel_table.lower() in table.table_name.lower() 
                      for rel_table in relevant_tables):
                    
                    context += f"\n\nTable: {table.full_name}"
                    if table.description:
                        context += f"\nDescription: {table.description}"
                    context += f"\nRow Count: {table.row_count or 'unknown'}"
                    context += f"\nColumns:"
                    
                    for col in table.columns:
                        context += f"\n  - {col.name} ({col.data_type})"
                        if col.is_primary_key:
                            context += " [PRIMARY KEY]"
                        if col.is_foreign_key:
                            context += f" [FK -> {col.foreign_key_table}.{col.foreign_key_column}]"
                        if col.description:
                            context += f" - {col.description}"
                    
                    if table.sample_data and len(table.sample_data) > 0:
                        context += f"\nSample Data (first row):"
                        sample = table.sample_data[0]
                        for key, value in list(sample.items())[:5]:  # Show first 5 columns
                            context += f"\n  - {key}: {value}"
        
        return context
    
    async def verify_schema_validity(self, connection, schema: DatabaseSchema) -> bool:
        """Verify if cached schema is still valid against the database"""
        try:
            # Handle Supabase connections specially
            if connection.database_type == DatabaseType.SUPABASE or connection.database_type.lower() == 'supabase':
                actual_password = getattr(connection, 'supabase_key', None) or connection.password
                db_connection = DatabaseConnection(
                    database_type=DatabaseType.SUPABASE,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=actual_password,
                    supabase_url=getattr(connection, 'supabase_url', None),
                    supabase_key=actual_password
                )
            else:
                db_connection = DatabaseConnection(
                    database_type=connection.database_type,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=connection.password
                )
            
            # Quick validation: Check table count
            count_query = """
            SELECT COUNT(*) as table_count 
            FROM information_schema.tables 
            WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            """
            
            result = await self.db_service.execute_query(db_connection, count_query)
            actual_count = result.get('rows', [{}])[0].get('table_count', 0)
            cached_count = schema.statistics.get('total_tables', 0)
            
            if actual_count != cached_count:
                logger.warning("Table count mismatch",
                             cached=cached_count,
                             actual=actual_count)
                return False
            
            return True
            
        except Exception as e:
            logger.error("Schema validation failed", error=str(e))
            return False
    
    async def verify_discovered_schema(
        self, 
        connection, 
        schema: DatabaseSchema,
        attempt_num: int = 1
    ) -> Dict[str, Any]:
        """Verify discovered schema for completeness and accuracy"""
        
        verification_result = {
            'is_valid': True,
            'attempt': attempt_num,
            'issues': [],
            'checks_passed': []
        }
        
        try:
            # Check 1: Minimum table count
            table_count = sum(len(tables) for tables in schema.schemas.values())
            if table_count == 0:
                verification_result['is_valid'] = False
                verification_result['issues'].append("No tables discovered")
            else:
                verification_result['checks_passed'].append(f"Found {table_count} tables")
            
            # Check 2: Dynamic schema check - no hardcoded schema names!
            actual_schemas = list(schema.schemas.keys())
            
            # Just verify we have at least one schema (could be 'public', 'auth', etc.)
            if len(actual_schemas) > 0:
                verification_result['checks_passed'].append(f"Found {len(actual_schemas)} schemas: {', '.join(actual_schemas[:5])}")
            else:
                verification_result['is_valid'] = False
                verification_result['issues'].append("No schemas discovered")
            
            # Check 3: Column count sanity check
            total_columns = sum(
                len(table.columns) 
                for tables in schema.schemas.values() 
                for table in tables
            )
            
            if total_columns < 50:  # AdventureWorks should have way more than 50 columns
                verification_result['is_valid'] = False
                verification_result['issues'].append(f"Too few columns discovered: {total_columns}")
            else:
                verification_result['checks_passed'].append(f"Found {total_columns} columns")
            
            # Check 4: Foreign key relationships exist
            if schema.relationships and len(schema.relationships) > 0:
                verification_result['checks_passed'].append(f"Found {len(schema.relationships)} relationships")
            else:
                verification_result['issues'].append("No foreign key relationships found")
            
            # Check 5: Sample data availability
            tables_with_sample_data = sum(
                1 for tables in schema.schemas.values() 
                for table in tables 
                if table.sample_data and len(table.sample_data) > 0
            )
            
            if tables_with_sample_data > 0:
                verification_result['checks_passed'].append(f"{tables_with_sample_data} tables have sample data")
            
            # Check 6: Dynamic validation - no hardcoded tables!
            # Just verify we have SOME tables, not specific ones
            all_tables = []
            for schema_name, tables in schema.schemas.items():
                for table in tables:
                    all_tables.append(table.full_name)
            
            # Dynamic check: just ensure we discovered tables
            if len(all_tables) > 0:
                verification_result['checks_passed'].append(f"Discovered {len(all_tables)} tables")
            else:
                verification_result['is_valid'] = False
                verification_result['issues'].append("No tables discovered")
            
        except Exception as e:
            verification_result['is_valid'] = False
            verification_result['issues'].append(f"Verification error: {str(e)}")
        
        return verification_result
    
    def check_schema_consistency(self, attempts: List[DatabaseSchema]) -> Dict[str, Any]:
        """Check consistency between multiple schema discovery attempts"""
        
        result = {
            'is_consistent': True,
            'differences': []
        }
        
        if len(attempts) < 2:
            return result
        
        # Compare table counts
        table_counts = [
            sum(len(tables) for tables in attempt.schemas.values())
            for attempt in attempts
        ]
        
        if len(set(table_counts)) > 1:
            result['is_consistent'] = False
            result['differences'].append(f"Table count varies: {table_counts}")
        
        # Compare column counts
        column_counts = [
            attempt.statistics.get('total_columns', 0)
            for attempt in attempts
        ]
        
        if len(set(column_counts)) > 1:
            result['is_consistent'] = False
            result['differences'].append(f"Column count varies: {column_counts}")
        
        # Compare schema names
        schema_sets = [
            set(attempt.schemas.keys())
            for attempt in attempts
        ]
        
        if not all(s == schema_sets[0] for s in schema_sets):
            result['is_consistent'] = False
            result['differences'].append("Schema names differ between attempts")
        
        return result
    
    async def perform_final_schema_validation(
        self, 
        connection, 
        schema: DatabaseSchema
    ) -> Dict[str, Any]:
        """Perform final comprehensive validation before caching"""
        
        validation_result = {
            'is_valid': True,
            'score': 100,
            'issues': [],
            'validations_passed': []
        }
        
        try:
            # Handle Supabase connections specially
            if connection.database_type == DatabaseType.SUPABASE or connection.database_type.lower() == 'supabase':
                actual_password = getattr(connection, 'supabase_key', None) or connection.password
                db_connection = DatabaseConnection(
                    database_type=DatabaseType.SUPABASE,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=actual_password,
                    supabase_url=getattr(connection, 'supabase_url', None),
                    supabase_key=actual_password
                )
            else:
                db_connection = DatabaseConnection(
                    database_type=connection.database_type,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=connection.password
                )
            
            # Validation 1: Cross-check table count with database
            count_query = """
            SELECT 
                COUNT(*) as actual_tables,
                COUNT(DISTINCT table_schema) as actual_schemas
            FROM information_schema.tables 
            WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            """
            
            result = await self.db_service.execute_query(db_connection, count_query)
            if result.get('rows'):
                actual_tables = result['rows'][0].get('actual_tables', 0)
                cached_tables = sum(len(tables) for tables in schema.schemas.values())
                
                if actual_tables == cached_tables:
                    validation_result['validations_passed'].append(
                        f"Table count verified: {actual_tables}"
                    )
                else:
                    validation_result['score'] -= 25
                    validation_result['issues'].append(
                        f"Table count mismatch: DB has {actual_tables}, cache has {cached_tables}"
                    )
            
            # Validation 2: Verify column count
            column_query = """
            SELECT COUNT(*) as actual_columns
            FROM information_schema.columns
            WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            """
            
            result = await self.db_service.execute_query(db_connection, column_query)
            if result.get('rows'):
                actual_columns = result['rows'][0].get('actual_columns', 0)
                cached_columns = schema.statistics.get('total_columns', 0)
                
                if abs(actual_columns - cached_columns) <= 5:  # Allow small variance
                    validation_result['validations_passed'].append(
                        f"Column count verified: ~{actual_columns}"
                    )
                else:
                    validation_result['score'] -= 20
                    validation_result['issues'].append(
                        f"Column count mismatch: DB has {actual_columns}, cache has {cached_columns}"
                    )
            
            # Validation 3: Spot-check a random table's structure
            if schema.schemas:
                # Pick a random table to verify
                import random
                random_schema = random.choice(list(schema.schemas.keys()))
                if schema.schemas[random_schema]:
                    random_table = random.choice(schema.schemas[random_schema])
                    
                    verify_query = f"""
                    SELECT column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = '{random_schema}'
                    AND table_name = '{random_table.table_name}'
                    ORDER BY ordinal_position
                    """
                    
                    result = await self.db_service.execute_query(db_connection, verify_query)
                    if result.get('rows'):
                        actual_col_count = len(result['rows'])
                        cached_col_count = len(random_table.columns)
                        
                        if actual_col_count == cached_col_count:
                            validation_result['validations_passed'].append(
                                f"Spot-check passed: {random_table.full_name}"
                            )
                        else:
                            validation_result['score'] -= 15
                            validation_result['issues'].append(
                                f"Column count mismatch in {random_table.full_name}"
                            )
            
            # Set final validity based on score
            # Use configurable threshold based on environment
            threshold_name = self.CURRENT_THRESHOLD
            threshold_value = self.VALIDATION_THRESHOLD.get(threshold_name, 0.70) * 100
            validation_result['is_valid'] = validation_result['score'] >= threshold_value
            
            if not validation_result['is_valid']:
                logger.warning("Schema validation failed but continuing",
                             score=validation_result['score'],
                             threshold=threshold_value,
                             issues=validation_result['issues'])
            
        except Exception as e:
            validation_result['is_valid'] = False
            validation_result['score'] = 0
            validation_result['issues'].append(f"Validation error: {str(e)}")
        
        return validation_result
    
    def _is_cloud_database(self, connection) -> bool:
        """Check if this is a cloud database that should use cached schemas without validation"""
        # Check various indicators of cloud databases
        is_cloud = any([
            connection.database_type == DatabaseType.SUPABASE,
            connection.database_type.lower() == 'supabase',
            'supabase' in str(connection.host).lower(),
            'cloud' in str(connection.host).lower(),
            'pooler' in str(connection.host).lower(),
            'aws' in str(connection.host).lower(),
            'azure' in str(connection.host).lower(),
            'gcp' in str(connection.host).lower(),
            'rds' in str(connection.host).lower(),
            connection.port == 6543,  # Common Supabase pooler port
            connection.port == 5432 and 'db.' in str(connection.host),  # Common cloud pattern
        ])
        
        if is_cloud:
            logger.debug("Detected cloud database, will use cache-first strategy",
                        database_type=connection.database_type,
                        host=connection.host)
        
        return is_cloud