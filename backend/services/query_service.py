from domain.entities.query import Query
from domain.value_objects.query_result import QueryResult
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.external_services.llm_service import LLMService
from shared.constants import QueryStatus
from shared.exceptions import QueryExecutionError
from typing import List
from uuid import UUID
from datetime import datetime
import json
import structlog

logger = structlog.get_logger()


class QueryService:
    """Service for processing analytical queries."""
    
    def __init__(self, query_repository: QueryRepository, llm_service: LLMService):
        self.query_repository = query_repository
        self.llm_service = llm_service
    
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
        
        return query.id
    
    async def _process_query_async(self, query: Query):
        """Async processing of query - generate SQL and execute."""
        query.start_processing()
        await self.query_repository.update(query.id, status=query.status.value)
        
        # Generate SQL using LLM
        sql_result = await self.llm_service.generate_sql(
            question=query.question,
            schema_context=[],  # Would get from schema service
            connection_id=query.connection_id
        )
        
        query.generated_sql = sql_result["sql"]
        query.set_llm_usage(sql_result["tokens_used"], sql_result["cost"])
        
        # Execute SQL (placeholder - would use customer database connection)
        # result = await execute_sql_on_customer_db(query.generated_sql, query.connection_id)
        
        # Mock result for now
        mock_result = {
            "data": [{"column1": "value1"}],
            "columns": ["column1"],
            "row_count": 1,
            "execution_time_ms": 150.0
        }
        
        query.complete_successfully(
            result_preview=json.dumps(mock_result["data"][:100]),  # First 100 rows
            result_storage_url="s3://bucket/query_results/query_id.json",
            row_count=mock_result["row_count"],
            execution_time_ms=mock_result["execution_time_ms"]
        )
        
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