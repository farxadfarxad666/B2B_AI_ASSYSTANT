from infrastructure.database.models.query_model import QueryModel
from shared.constants import QueryStatus
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from uuid import UUID
from typing import List, Optional
import structlog

logger = structlog.get_logger()


class QueryRepository:
    """Repository for query persistence operations with proper tenant isolation."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(
        self,
        tenant_id: UUID,
        user_id: UUID,
        connection_id: UUID,
        question: str,
        status: str = "pending"
    ) -> QueryModel:
        """Create a new query."""
        query = QueryModel(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=connection_id,
            question=question,
            query_text=question,  # Use question as initial query_text
            status=status
        )
        self.session.add(query)
        await self.session.commit()
        await self.session.refresh(query)
        return query

    async def get_by_id(self, query_id: UUID) -> Optional[QueryModel]:
        """Get query by ID."""
        try:
            result = await self.session.execute(
                select(QueryModel).where(QueryModel.id == query_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error("Failed to get query by id", query_id=query_id, error=str(e))
            raise

    async def update(
        self,
        query_id: UUID,
        generated_sql: Optional[str] = None,
        status: Optional[str] = None,
        result_preview: Optional[str] = None,
        result_storage_url: Optional[str] = None,
        row_count: Optional[int] = None,
        execution_time_ms: Optional[float] = None,
        llm_tokens_used: Optional[int] = None,
        llm_cost: Optional[float] = None,
        completed_at: Optional[str] = None,
        error_message: Optional[str] = None,
        processing_details: Optional[dict] = None  # Add support for processing details
    ) -> Optional[QueryModel]:
        """Update query fields."""
        try:
            result = await self.session.execute(
                select(QueryModel).where(QueryModel.id == query_id)
            )
            query = result.scalar_one_or_none()
            
            if query:
                if generated_sql is not None:
                    query.generated_sql = generated_sql
                if status is not None:
                    query.status = status
                if result_preview is not None:
                    query.result_preview = result_preview
                if result_storage_url is not None:
                    query.result_storage_url = result_storage_url
                if row_count is not None:
                    query.row_count = row_count
                if execution_time_ms is not None:
                    query.execution_time_ms = execution_time_ms
                if llm_tokens_used is not None:
                    query.llm_tokens_used = llm_tokens_used
                if llm_cost is not None:
                    query.llm_cost = llm_cost
                if completed_at is not None:
                    query.completed_at = completed_at
                if error_message is not None:
                    query.error_message = error_message
                if processing_details is not None:
                    # Store processing details in the result field temporarily
                    # This will be overwritten when actual results come in
                    if query.result is None or not isinstance(query.result, dict):
                        query.result = {}
                    # Ensure we have a dict before trying to merge
                    existing_result = query.result if isinstance(query.result, dict) else {}
                    query.result = {**existing_result, "processing_details": processing_details}
                
                await self.session.commit()
                await self.session.refresh(query)
            
            return query
        except Exception as e:
            logger.error("Failed to update query", query_id=query_id, error=str(e))
            raise
    
    async def get_by_user(self, user_id: UUID, tenant_id: UUID, limit: int = 50) -> List[QueryModel]:
        """Get queries by user ID with tenant isolation."""
        try:
            result = await self.session.execute(
                select(QueryModel)
                .where(and_(
                    QueryModel.user_id == user_id,
                    QueryModel.tenant_id == tenant_id
                ))
                .order_by(desc(QueryModel.created_at))
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get queries by user", user_id=user_id, tenant_id=tenant_id, error=str(e))
            raise
    
    async def get_by_status(self, status: QueryStatus, tenant_id: UUID) -> List[QueryModel]:
        """Get queries by status with tenant isolation."""
        try:
            result = await self.session.execute(
                select(QueryModel)
                .where(and_(
                    QueryModel.status == status.value,
                    QueryModel.tenant_id == tenant_id
                ))
                .order_by(desc(QueryModel.created_at))
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get queries by status", status=status, tenant_id=tenant_id, error=str(e))
            raise
    
    async def get_tenant_queries(self, tenant_id: UUID, limit: int = 100) -> List[QueryModel]:
        """Get queries by tenant ID."""
        try:
            result = await self.session.execute(
                select(QueryModel)
                .where(QueryModel.tenant_id == tenant_id)
                .order_by(desc(QueryModel.created_at))
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get tenant queries", tenant_id=tenant_id, error=str(e))
            raise
    
    async def delete(self, query_id: UUID) -> bool:
        """Delete a query by ID."""
        try:
            result = await self.session.execute(
                select(QueryModel).where(QueryModel.id == query_id)
            )
            query = result.scalar_one_or_none()
            
            if query:
                await self.session.delete(query)
                await self.session.commit()
                return True
            return False
        except Exception as e:
            logger.error("Failed to delete query", query_id=query_id, error=str(e))
            await self.session.rollback()
            raise