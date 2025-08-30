from domain.entities.query import Query
from domain.value_objects.query_result import QueryResult
from infrastructure.database.models.query_model import QueryModel
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService
from services.webhook_service import webhook_service
from services.visualization_service import visualization_service, ChartConfig, ChartType
from services.mcp_bridge_service import mcp_bridge
from services.schema_cache_service import SchemaCacheService
from shared.constants import QueryStatus
from shared.exceptions import QueryExecutionError
from typing import List, Dict, Any, Optional
from uuid import UUID
import uuid
from datetime import datetime
import json
import pandas as pd
import asyncio
import structlog

logger = structlog.get_logger()


class QueryService:
    """Service for processing analytical queries."""
    
    def __init__(self, query_repository: QueryRepository, llm_service: LLMService, connection_repository: ConnectionRepository):
        self.query_repository = query_repository
        self.llm_service = llm_service
        self.connection_repository = connection_repository
        self.schema_cache_service = SchemaCacheService(connection_repository)
    
    async def process_question(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: UUID,
        question: str
    ) -> UUID:
        """Process a natural language question into SQL and execute it."""
        
        query = Query(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=connection_id,
            question=question
        )
        
        # Save initial query and get the database ID
        created_query = await self.query_repository.create(
            tenant_id=query.tenant_id,
            user_id=query.user_id,
            connection_id=query.connection_id,
            question=query.question,
            status=query.status.value
        )
        
        # Update the domain object with the database ID
        query.id = created_query.id
        
        # Process asynchronously (would typically use Celery here)
        try:
            await self._process_query_async(query)
        except Exception as e:
            logger.error("Query processing failed", query_id=query.id, error=str(e))
            query.fail(str(e))
            await self.query_repository.update(query.id, 
                                             status=query.status.value,
                                             error_message=query.error_message)
            
            # Send webhook notification for failed query
            try:
                await webhook_service.send_query_completed_webhook(
                    tenant_id=str(query.tenant_id),
                    query_id=str(query.id),
                    status="failed",
                    metadata={
                        "error_message": query.error_message,
                        "question": query.question
                    }
                )
                logger.info("Query failure webhook sent successfully", 
                           query_id=query.id, tenant_id=query.tenant_id)
            except Exception as webhook_error:
                logger.warning("Failed to send query failure webhook", 
                              query_id=query.id, tenant_id=query.tenant_id, error=str(webhook_error))
        
        return created_query.id
    
    async def create_visualization(
        self, 
        query_id: UUID,
        chart_type: ChartType = None,
        x_column: str = None,
        y_column: str = None,
        title: str = None
    ) -> Dict[str, Any]:
        """Create a visualization from query results."""
        
        # Get query result
        query_result = await self.get_query_result(query_id)
        
        if not query_result.data:
            raise QueryExecutionError("No data available for visualization")
        
        # Auto-suggest chart type if not provided
        if not chart_type:
            df = pd.DataFrame(query_result.data)
            chart_type = await visualization_service.suggest_chart_type(df)
        
        # Auto-detect columns if not provided
        if not x_column and query_result.columns:
            x_column = query_result.columns[0]
        
        if not y_column and len(query_result.columns) > 1:
            y_column = query_result.columns[1]
        
        # Create chart configuration
        config = ChartConfig(
            title=title or f"Visualization for Query {query_id}",
            chart_type=chart_type,
            x_column=x_column,
            y_column=y_column,
            width=900,
            height=600
        )
        
        # Generate visualization
        viz_result = await visualization_service.create_visualization(
            data=query_result.data,
            config=config
        )
        
        logger.info("Visualization created", query_id=query_id, chart_type=chart_type.value)
        
        return {
            "query_id": query_id,
            "chart_html": viz_result.chart_html,
            "chart_json": viz_result.chart_json,
            "insights": viz_result.insights,
            "data_summary": viz_result.data_summary,
            "chart_config": {
                "type": config.chart_type.value,
                "title": config.title,
                "x_column": config.x_column,
                "y_column": config.y_column
            }
        }
    
    async def create_dashboard(self, query_ids: List[UUID]) -> Dict[str, Any]:
        """Create a multi-chart dashboard from multiple queries."""
        
        dashboard_charts = []
        
        for query_id in query_ids:
            try:
                viz_result = await self.create_visualization(query_id)
                dashboard_charts.append(viz_result)
            except Exception as e:
                logger.warning("Failed to create chart for query", query_id=query_id, error=str(e))
                continue
        
        return {
            "dashboard_id": str(uuid.uuid4()),
            "charts": dashboard_charts,
            "created_at": datetime.now().isoformat(),
            "total_charts": len(dashboard_charts)
        }
    
    async def _process_query_async(self, query: Query):
        """Async processing of query - generate SQL and execute."""
        query.start_processing()
        await self.query_repository.update(query.id, status=query.status.value)
        
        try:
            # Get database connection info
            connection = await self.connection_repository.get_by_id(query.connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {query.connection_id} not found")
            
            # Connect to database via MCP if not already connected
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id = str(query.connection_id)
            
            # Try MCP connection but don't fail if it doesn't work
            mcp_connected = False
            try:
                mcp_connected = await mcp_bridge.connect_to_database(connection_id, db_config)
            except Exception as mcp_error:
                logger.warning("MCP connection failed, using direct connection", 
                             connection_id=connection_id, error=str(mcp_error))
                mcp_connected = False
            
            # FIRST: Try to get cached schema for better query generation
            # Check if schema exists first
            cache_file = self.schema_cache_service.get_cache_file_path(
                connection.database_name, 
                query.connection_id
            )
            
            is_first_time = not cache_file.exists()
            
            if is_first_time:
                # Update query status to indicate schema discovery
                await self.query_repository.update(
                    query.id, 
                    status="discovering_schema",
                    processing_details={
                        "message": "First-time setup: Discovering database structure...",
                        "stage": "schema_discovery",
                        "steps": [
                            "Connecting to database",
                            "Discovering tables and columns", 
                            "Verifying relationships",
                            "Validating schema accuracy"
                        ],
                        "is_first_time": True
                    }
                )
                await self.query_repository.session.commit()  # Force commit to ensure status is saved
                
                logger.info("First-time schema discovery starting", 
                          query_id=query.id,
                          database=connection.database_name)
                
                # Add a small delay to ensure frontend can detect the status
                await asyncio.sleep(0.5)
            
            cached_schema = await self.schema_cache_service.get_or_discover_schema(query.connection_id)
            schema_context = {}
            
            if cached_schema:
                logger.info("Using cached database schema", 
                          database=cached_schema.database_name,
                          tables_count=cached_schema.statistics.get('total_tables', 0))
                
                # Convert cached schema to context format for LLM
                schema_context = {
                    "database_type": connection.database_type.value,
                    "database": connection.database_name,
                    "full_schema": cached_schema,  # Pass full schema object
                    "tables": []  # Will be populated below
                }
                
                # Extract table list for backward compatibility
                for schema_name, tables in cached_schema.schemas.items():
                    for table in tables:
                        table_info = {
                            "schema": schema_name,
                            "name": table.table_name,
                            "full_name": table.full_name,
                            "columns": [
                                {
                                    "name": col.name,
                                    "type": col.data_type,
                                    "is_primary_key": col.is_primary_key,
                                    "is_foreign_key": col.is_foreign_key,
                                    "foreign_key": f"{col.foreign_key_table}.{col.foreign_key_column}" if col.is_foreign_key else None
                                }
                                for col in table.columns
                            ],
                            "row_count": table.row_count,
                            "primary_keys": table.primary_keys,
                            "foreign_keys": table.foreign_keys
                        }
                        schema_context["tables"].append(table_info)
            
            # If no cached schema, try MCP as fallback
            elif mcp_connected:
                try:
                    mcp_schema = await mcp_bridge.get_schema_context(connection_id)
                    # MCP returns a list of tables, wrap it in the expected format
                    if isinstance(mcp_schema, list):
                        schema_context = {
                            "tables": mcp_schema,
                            "database_type": connection.database_type.value,
                            "database": connection.database_name
                        }
                    else:
                        schema_context = {"tables": [], "database_type": connection.database_type.value}
                except Exception as e:
                    logger.warning("Failed to get schema from MCP", error=str(e))
                    schema_context = {"tables": [], "database_type": connection.database_type.value}
            else:
                # Basic schema context when neither cached schema nor MCP available
                schema_context = {
                    "database_type": connection.database_type.value,
                    "tables": [],  # Would need to implement direct schema introspection
                    "database": connection.database_name
                }
            
            # Generate SQL using LLM with enhanced schema context
            sql_result = await self.llm_service.generate_sql(
                question=query.question,
                schema_context=schema_context,  # Pass full context now
                connection_id=query.connection_id,
                cached_schema=cached_schema  # Pass cached schema for better query generation
            )
            
            query.generated_sql = sql_result["sql"]
            query.set_llm_usage(sql_result["tokens_used"], sql_result["cost"])
            
            logger.info("Generated SQL", 
                       query_id=query.id, 
                       sql=query.generated_sql[:200] if query.generated_sql else "None",
                       schema_tables=len(schema_context.get("tables", [])))
            
            # Execute SQL directly via database connection
            try:
                logger.info("Executing query directly via database connection", 
                          query_id=query.id, 
                          sql=query.generated_sql[:200] if query.generated_sql else "None")
                
                from infrastructure.database.customer_db import CustomerDatabaseService
                from domain.value_objects.database_connection import DatabaseConnection
                db_service = CustomerDatabaseService()
                
                # Create proper DatabaseConnection object
                db_connection = DatabaseConnection(
                    database_type=connection.database_type,
                    host=connection.host,
                    port=connection.port,
                    database=connection.database_name,
                    username=connection.username,
                    password=connection.password
                )
                
                # Execute the query directly
                db_result = await db_service.execute_query(db_connection, query.generated_sql, limit=1000)
                
                # Convert to MCPQueryResult format for consistency
                from services.mcp_bridge_service import MCPQueryResult
                result = MCPQueryResult(
                    data=db_result.get('rows', []),
                    columns=db_result.get('columns', []),
                    row_count=db_result.get('row_count', 0),
                    execution_time_ms=db_result.get('execution_time_ms', 0.0),
                    success=True,
                    error_message=None
                )
                
                logger.info("Direct database execution successful", 
                          query_id=query.id,
                          row_count=result.row_count,
                          execution_time=result.execution_time_ms)
                
            except Exception as e:
                logger.error("Direct database execution failed", 
                           query_id=query.id, 
                           error=str(e))
                
                # Fallback to MCP if direct execution fails
                result = None
                if mcp_connected:
                    try:
                        result = await mcp_bridge.execute_query(
                            connection_id=connection_id,
                            sql=query.generated_sql,
                            limit=1000
                        )
                        logger.info("MCP fallback execution successful", query_id=query.id)
                    except Exception as mcp_error:
                        logger.warning("MCP fallback execution also failed", error=str(mcp_error))
                        result = None
                
                # If both direct and MCP failed, return error result
                if not result:
                    from services.mcp_bridge_service import MCPQueryResult
                    result = MCPQueryResult(
                        data=[],
                        columns=[],
                        row_count=0,
                        execution_time_ms=0.0,
                        success=False,
                        error_message=f"Query execution failed: {str(e)}"
                    )
            
            if not result.success:
                raise QueryExecutionError(f"Query execution failed: {result.error_message}")
            
            # Store result
            query.complete_successfully(
                result_preview=json.dumps(result.data[:100]),  # First 100 rows
                result_storage_url=f"memory://query_results/{query.id}",  # In-memory for now
                row_count=result.row_count,
                execution_time_ms=result.execution_time_ms
            )
            
            logger.info("Query executed successfully", 
                       query_id=query.id,
                       row_count=result.row_count,
                       execution_time=result.execution_time_ms)
            
        except Exception as e:
            logger.error("Query processing failed", 
                        query_id=query.id, 
                        error=str(e))
            raise
        
        await self.query_repository.update(
            query.id,
            generated_sql=query.generated_sql,
            status=query.status.value,
            result_preview=query.result_preview,
            result_storage_url=query.result_storage_url,
            row_count=query.row_count,
            execution_time_ms=query.execution_time_ms,
            llm_tokens_used=query.llm_tokens_used,
            llm_cost=query.llm_cost,
            completed_at=query.completed_at
        )
        
        # Send webhook notification for successful completion
        try:
            await webhook_service.send_query_completed_webhook(
                tenant_id=str(query.tenant_id),
                query_id=str(query.id),
                status="success",
                row_count=query.row_count,
                preview_url=query.result_storage_url,
                metadata={
                    "execution_time_ms": query.execution_time_ms,
                    "llm_tokens_used": query.llm_tokens_used,
                    "llm_cost": query.llm_cost,
                    "question": query.question
                }
            )
            logger.info("Query completion webhook sent successfully", 
                       query_id=query.id, tenant_id=query.tenant_id)
        except Exception as e:
            logger.warning("Failed to send query completion webhook", 
                          query_id=query.id, tenant_id=query.tenant_id, error=str(e))
    
    async def get_query_result(self, query_id: UUID) -> QueryResult:
        """Get query execution result."""
        query_data = await self.query_repository.get_by_id(query_id)
        if not query_data:
            raise QueryExecutionError("Query not found")
        
        if query_data.status != QueryStatus.COMPLETED.value:
            raise QueryExecutionError("Query not completed yet")
        
        return QueryResult(
            data=json.loads(query_data.result_preview or "[]"),
            columns=["column1"],  # Would parse from result
            row_count=query_data.row_count or 0,
            execution_time_ms=query_data.execution_time_ms or 0,
            query_id=str(query_data.id),
            cached=query_data.cached,
            created_at=query_data.created_at
        )
    
    async def get_user_queries(self, user_id: UUID, tenant_id: UUID, limit: int = 50) -> List[QueryModel]:
        """Get user's query history with tenant isolation."""
        return await self.query_repository.get_by_user(user_id, tenant_id, limit)

    async def process_question_with_viz(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: UUID,
        question: str
    ) -> Dict[str, Any]:
        """Process a natural language question and return visualization specification."""
        
        try:
            # Get database connection info
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {connection_id} not found")
            
            # Connect to database via MCP if not already connected
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id_str = str(connection_id)
            
            # Ensure MCP connection
            mcp_connected = await mcp_bridge.connect_to_database(connection_id_str, db_config)
            if not mcp_connected:
                raise QueryExecutionError("Failed to connect to database via MCP")
            
            # Get schema context from MCP server
            mcp_schema = await mcp_bridge.get_schema_context(connection_id_str)
            # MCP returns a list of tables, wrap it in the expected format
            if isinstance(mcp_schema, list):
                schema_context = {
                    "tables": mcp_schema,
                    "database_type": connection.database_type.value,
                    "database": connection.database_name
                }
            else:
                schema_context = {"tables": [], "database_type": connection.database_type.value}
            
            # Generate SQL and visualization specification using enhanced LLM service
            result = await self.llm_service.generate_with_viz_spec(
                question=question,
                schema_context=schema_context.get("tables", []),
                connection_id=connection_id,
                datasource_id=f"{connection.database_type.value}:{connection.name}"
            )
            
            # Execute SQL to get preview data
            query_result = await mcp_bridge.execute_query(
                connection_id=connection_id_str,
                sql=result["sql"],
                limit=100  # Preview data only
            )
            
            if not query_result.success:
                raise QueryExecutionError(f"Query execution failed: {query_result.error_message}")
            
            # Format preview data
            preview_data = {
                "columns": query_result.columns or [],
                "rows": query_result.data or []
            }
            
            logger.info("Question processed with visualization", 
                       question=question[:100], 
                       row_count=query_result.row_count)
            
            return {
                "viz_spec": result["viz_spec"],
                "preview_data": preview_data,
                "explanation": result.get("explanation"),
                "confidence": result.get("confidence", 0.8)
            }
            
        except Exception as e:
            logger.error("Question processing with viz failed", 
                        question=question, 
                        error=str(e))
            raise QueryExecutionError(f"Failed to process question: {str(e)}")

    async def execute_sql(
        self,
        datasource_id: str,
        sql: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute SQL with parameters and return results."""
        # This is a simplified implementation
        # In practice, you would need to map datasource_id to connection
        # and handle parameter substitution properly
        
        # For now, return mock data
        # TODO: Implement proper SQL execution with parameter substitution
        
        return {
            "columns": ["column1", "column2"],
            "rows": [["value1", "value2"], ["value3", "value4"]],
            "row_count": 2
        }