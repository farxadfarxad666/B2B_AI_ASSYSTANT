from domain.entities.query import Query
from domain.value_objects.query_result import QueryResult
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService
from services.webhook_service import webhook_service
from services.visualization_service import visualization_service, ChartConfig, ChartType
from services.mcp_client_service import mcp_client
from shared.constants import QueryStatus
from shared.exceptions import QueryExecutionError
from typing import List, Dict, Any
from uuid import UUID
import uuid
from datetime import datetime
import json
import pandas as pd
import structlog

logger = structlog.get_logger()


class QueryService:
    """Service for processing analytical queries."""
    
    def __init__(self, query_repository: QueryRepository, llm_service: LLMService, connection_repository: ConnectionRepository):
        self.query_repository = query_repository
        self.llm_service = llm_service
        self.connection_repository = connection_repository
    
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
        
        # Save initial query
        await self.query_repository.create(
            tenant_id=query.tenant_id,
            user_id=query.user_id,
            connection_id=query.connection_id,
            question=query.question,
            status=query.status.value
        )
        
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
        
        return query.id
    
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
            
            # Ensure MCP connection
            mcp_connected = await mcp_client.connect_to_database(connection_id, db_config)
            if not mcp_connected:
                raise QueryExecutionError("Failed to connect to database via MCP")
            
            # Get schema context from MCP server
            schema_context = await mcp_client.get_schema_context(connection_id)
            
            # Generate SQL using LLM with real schema context
            sql_result = await self.llm_service.generate_sql(
                question=query.question,
                schema_context=schema_context,
                connection_id=query.connection_id
            )
            
            query.generated_sql = sql_result["sql"]
            query.set_llm_usage(sql_result["tokens_used"], sql_result["cost"])
            
            logger.info("Generated SQL", 
                       query_id=query.id, 
                       sql=query.generated_sql[:200],
                       schema_tables=len(schema_context))
            
            # Execute SQL via MCP server
            result = await mcp_client.execute_query(
                connection_id=connection_id,
                sql=query.generated_sql,
                limit=1000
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
    
    async def get_user_queries(self, user_id: UUID, limit: int = 50) -> List[Query]:
        """Get user's query history."""
        return await self.query_repository.get_by_user(user_id, limit)