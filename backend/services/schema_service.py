from domain.entities.schema_info import SchemaInfo, TableInfo, ColumnInfo
from infrastructure.repositories.schema_repository import SchemaRepository
from infrastructure.database.customer_db import customer_db_manager
from typing import List, Dict, Any
from uuid import UUID
import structlog

logger = structlog.get_logger()


class SchemaService:
    """Service for managing database schema information."""
    
    def __init__(self, schema_repository: SchemaRepository):
        self.schema_repository = schema_repository
    
    async def scan_database_schema(self, connection_id: UUID) -> None:
        """Scan and store database schema information."""
        
        customer_db = await customer_db_manager.get_connection(str(connection_id))
        if not customer_db:
            raise ValueError("Connection not found")
        
        try:
            # Get database schemas
            async for session in customer_db.get_session():
                # Query information_schema to get schemas, tables, columns
                schemas_query = """
                SELECT DISTINCT table_schema 
                FROM information_schema.tables 
                WHERE table_schema NOT IN ('information_schema', 'pg_catalog', 'mysql', 'sys', 'performance_schema')
                """
                
                result = await session.execute(schemas_query)
                schema_names = [row[0] for row in result.fetchall()]
                
                for schema_name in schema_names:
                    # Create or update schema info
                    schema_info = SchemaInfo(
                        connection_id=connection_id,
                        name=schema_name
                    )
                    
                    schema_info.mark_as_scanned()
                    
                    # Save schema (would use repository)
                    # schema_id = await self.schema_repository.create_schema(schema_info)
                    
                    # Get tables for this schema
                    tables_query = """
                    SELECT table_name, 
                           (SELECT COUNT(*) FROM information_schema.columns 
                            WHERE table_schema = ? AND table_name = t.table_name) as column_count
                    FROM information_schema.tables t
                    WHERE table_schema = ? AND table_type = 'BASE TABLE'
                    """
                    
                    tables_result = await session.execute(tables_query, (schema_name, schema_name))
                    
                    for table_name, column_count in tables_result.fetchall():
                        table_info = TableInfo(
                            schema_id=schema_info.id,
                            name=table_name
                        )
                        
                        # Get row count (with limit for performance)
                        try:
                            count_query = f"SELECT COUNT(*) FROM {schema_name}.{table_name} LIMIT 1000000"
                            count_result = await session.execute(count_query)
                            row_count = count_result.fetchone()[0]
                            
                            # Get sample data
                            sample_query = f"SELECT * FROM {schema_name}.{table_name} LIMIT 5"
                            sample_result = await session.execute(sample_query)
                            sample_data = [dict(row) for row in sample_result.fetchall()]
                            
                            table_info.update_stats(row_count, str(sample_data))
                            
                        except Exception as e:
                            logger.warning("Failed to get table stats", 
                                         table=f"{schema_name}.{table_name}", 
                                         error=str(e))
                        
                        # Get column information
                        columns_query = """
                        SELECT column_name, data_type, is_nullable, column_default,
                               CASE WHEN column_name LIKE '%id%' THEN 'potential_id'
                                    WHEN column_name LIKE '%email%' THEN 'email'
                                    WHEN column_name LIKE '%phone%' THEN 'phone'
                                    WHEN column_name LIKE '%address%' THEN 'address'
                                    ELSE NULL END as pii_hint
                        FROM information_schema.columns
                        WHERE table_schema = ? AND table_name = ?
                        ORDER BY ordinal_position
                        """
                        
                        columns_result = await session.execute(columns_query, (schema_name, table_name))
                        
                        for col_name, data_type, is_nullable, default_val, pii_hint in columns_result.fetchall():
                            column_info = ColumnInfo(
                                table_id=table_info.id,
                                name=col_name,
                                data_type=data_type,
                                is_nullable=(is_nullable == 'YES'),
                                pii_tag=pii_hint
                            )
                            
                            # Auto-classify PII if hints found
                            if pii_hint:
                                column_info.classify_as_pii(pii_hint)
                
                break  # Only process first session
                
            logger.info("Database schema scan completed", connection_id=connection_id)
            
        except Exception as e:
            logger.error("Schema scan failed", connection_id=connection_id, error=str(e))
            raise
    
    async def get_schema_context(self, connection_id: UUID, search_terms: List[str]) -> List[Dict[str, Any]]:
        """Get relevant schema context for LLM query generation."""
        
        # Get tables matching search terms
        relevant_tables = []
        for term in search_terms:
            tables = await self.schema_repository.search_tables(connection_id, term)
            relevant_tables.extend(tables)
        
        # Build context for LLM
        schema_context = []
        for table in relevant_tables[:10]:  # Limit to 10 most relevant tables
            columns = await self.schema_repository.get_columns_by_table(table.id)
            
            table_context = {
                "table_name": table.name,
                "description": table.description,
                "row_count": table.row_count,
                "columns": [
                    {
                        "name": col.name,
                        "type": col.data_type,
                        "nullable": col.is_nullable,
                        "is_pk": col.is_primary_key,
                        "description": col.description
                    }
                    for col in columns
                ]
            }
            schema_context.append(table_context)
        
        return schema_context
    
    async def search_tables(self, connection_id: UUID, search_term: str) -> List[TableInfo]:
        """Search for tables by name."""
        return await self.schema_repository.search_tables(connection_id, search_term)