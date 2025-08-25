from domain.entities.query import Query
from shared.constants import QueryStatus
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from uuid import UUID
from typing import List
import structlog

logger = structlog.get_logger()


class QueryRepository:
    """Repository for query persistence operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_user(self, user_id: UUID, limit: int = 50) -> List[Query]:
        """Get queries by user ID."""
        try:
            result = await self.session.execute(
                select(Query)
                .where(Query.user_id == user_id)
                .order_by(desc(Query.created_at))
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get queries by user", user_id=user_id, error=str(e))
            raise
    
    async def get_by_status(self, status: QueryStatus) -> List[Query]:
        """Get queries by status."""
        try:
            result = await self.session.execute(
                select(Query).where(Query.status == status)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get queries by status", status=status, error=str(e))
            raise
    
    async def get_tenant_queries(self, tenant_id: UUID, limit: int = 100) -> List[Query]:
        """Get queries by tenant ID."""
        try:
            result = await self.session.execute(
                select(Query)
                .where(Query.tenant_id == tenant_id)
                .order_by(desc(Query.created_at))
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get tenant queries", tenant_id=tenant_id, error=str(e))
            raise