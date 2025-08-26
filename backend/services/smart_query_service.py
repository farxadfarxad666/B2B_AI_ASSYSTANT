"""
Smart Query Service - Intelligently routes between MCP and LLM based on request type
"""
from domain.entities.query import Query
from domain.value_objects.query_result import QueryResult
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService
from services.mcp_bridge_service import mcp_bridge, MCPQueryResult
from services.webhook_service import webhook_service
from shared.constants import QueryStatus
from shared.exceptions import QueryExecutionError
from typing import List, Dict, Any, Optional
from uuid import UUID
import json
import structlog

logger = structlog.get_logger()


class SmartQueryService:
    """
    Smart service that routes queries intelligently:
    1. Direct SQL queries -> MCP only
    2. Schema inspection -> MCP only  
    3. Natural language questions -> MCP first, LLM fallback if needed
    4. Complex analytics -> LLM for generation, MCP for execution
    """
    
    def __init__(self, query_repository: QueryRepository, llm_service: LLMService, connection_repository: ConnectionRepository):
        self.query_repository = query_repository
        self.llm_service = llm_service
        self.connection_repository = connection_repository
    
    async def execute_direct_sql(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: UUID,
        sql: str
    ) -> Dict[str, Any]:
        """Execute direct SQL query via MCP only - no LLM needed"""
        
        try:
            # Get connection details
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {connection_id} not found")
            
            # Build database config
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id_str = str(connection_id)
            
            # Connect to database via MCP
            mcp_connected = await mcp_bridge.connect_to_database(connection_id_str, db_config)
            if not mcp_connected:
                raise QueryExecutionError("Failed to connect to database")
            
            # Execute SQL directly
            result = await mcp_bridge.execute_query(
                connection_id=connection_id_str,
                sql=sql,
                limit=1000
            )
            
            if not result.success:
                raise QueryExecutionError(f"Query execution failed: {result.error_message}")
            
            logger.info("Direct SQL executed successfully", 
                       sql=sql[:100],
                       row_count=result.row_count)
            
            return {
                "success": True,
                "data": result.data,
                "columns": result.columns,
                "row_count": result.row_count,
                "execution_time_ms": result.execution_time_ms,
                "query_type": "direct_sql"
            }
            
        except Exception as e:
            logger.error("Direct SQL execution failed", sql=sql[:100], error=str(e))
            raise QueryExecutionError(f"Failed to execute SQL: {str(e)}")
    
    async def process_natural_language_question(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: UUID,
        question: str,
        use_llm: bool = True
    ) -> UUID:
        """
        Process natural language question - MCP for execution, LLM only when requested
        """
        
        # Create query record
        query = Query(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=connection_id,
            question=question
        )
        
        # Save initial query
        created_query = await self.query_repository.create(
            tenant_id=query.tenant_id,
            user_id=query.user_id,
            connection_id=query.connection_id,
            question=query.question,
            status=query.status.value
        )
        
        query.id = created_query.id
        
        try:
            # Get connection details
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {connection_id} not found")
            
            # Build database config
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id_str = str(connection_id)
            
            # Try MCP connection first
            mcp_connected = await mcp_bridge.connect_to_database(connection_id_str, db_config)
            
            if mcp_connected and use_llm:
                # Get schema context from MCP
                schema_context = await mcp_bridge.get_schema_context(connection_id_str)
                
                # Use LLM to generate SQL from natural language
                sql_result = await self.llm_service.generate_sql(
                    question=question,
                    schema_context=schema_context,
                    connection_id=connection_id
                )
                
                query.generated_sql = sql_result["sql"]
                query.set_llm_usage(sql_result["tokens_used"], sql_result["cost"])
                
                # Execute generated SQL via MCP
                result = await mcp_bridge.execute_query(
                    connection_id=connection_id_str,
                    sql=query.generated_sql,
                    limit=1000
                )
                
                if result.success:
                    query.complete_successfully(
                        result_preview=json.dumps(result.data[:100]),
                        result_storage_url=f"memory://query_results/{query.id}",
                        row_count=result.row_count,
                        execution_time_ms=result.execution_time_ms
                    )
                    logger.info("Natural language query processed successfully with LLM+MCP", 
                               question=question[:100],
                               row_count=result.row_count)
                else:
                    raise QueryExecutionError(f"Query execution failed: {result.error_message}")
            
            elif mcp_connected and not use_llm:
                # MCP available but LLM disabled - return schema for user to write SQL
                schema_context = await mcp_bridge.get_schema_context(connection_id_str)
                
                query.complete_successfully(
                    result_preview=json.dumps({"schema_available": True, "tables": len(schema_context)}),
                    result_storage_url=f"memory://schema_context/{query.id}",
                    row_count=0,
                    execution_time_ms=0
                )
                logger.info("Schema context provided - LLM disabled", 
                           question=question[:100],
                           table_count=len(schema_context))
            
            else:
                # MCP not available - use mock response
                query.complete_successfully(
                    result_preview=json.dumps([{"message": "Database not available - please check connection"}]),
                    result_storage_url=f"memory://mock_result/{query.id}",
                    row_count=1,
                    execution_time_ms=0
                )
                logger.warning("Using mock result - MCP not available", question=question[:100])
            
            # Update query record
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
            
            # Send webhook notification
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
                        "question": query.question,
                        "used_llm": use_llm and mcp_connected
                    }
                )
            except Exception as webhook_error:
                logger.warning("Failed to send webhook", query_id=query.id, error=str(webhook_error))
            
            return query.id
            
        except Exception as e:
            logger.error("Natural language query processing failed", 
                        query_id=query.id, 
                        question=question[:100],
                        error=str(e))
            
            # Update query as failed
            query.fail(str(e))
            await self.query_repository.update(query.id, 
                                             status=query.status.value,
                                             error_message=query.error_message)
            
            return query.id
    
    async def get_database_schema(self, connection_id: UUID) -> Dict[str, Any]:
        """Get database schema via MCP only - no LLM needed"""
        
        try:
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {connection_id} not found")
            
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id_str = str(connection_id)
            
            # Connect and get schema via MCP
            mcp_connected = await mcp_bridge.connect_to_database(connection_id_str, db_config)
            if not mcp_connected:
                raise QueryExecutionError("Failed to connect to database")
            
            schema_context = await mcp_bridge.get_schema_context(connection_id_str)
            
            logger.info("Database schema retrieved via MCP", 
                       connection_id=connection_id,
                       table_count=len(schema_context))
            
            return {
                "success": True,
                "schema": schema_context,
                "connection_id": str(connection_id),
                "retrieved_at": None,  # Would set timestamp here
                "table_count": len(schema_context)
            }
            
        except Exception as e:
            logger.error("Schema retrieval failed", connection_id=connection_id, error=str(e))
            raise QueryExecutionError(f"Failed to get schema: {str(e)}")
    
    async def get_query_result(self, query_id: UUID) -> QueryResult:
        """Get query result - same as original service"""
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