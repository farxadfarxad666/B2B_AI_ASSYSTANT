from domain.repositories.query_repository import QueryRepository
from domain.entities.query import Query
from shared.constants import QueryStatus
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from uuid import UUID


class QueryRepositoryImpl(QueryRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Query)
    
    async def get_by_user(self, user_id: UUID, limit: int = 50) -> list[Query]:
        result = await self.session.execute(
            select(Query)
            .where(Query.user_id == user_id)
            .order_by(desc(Query.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_status(self, status: QueryStatus) -> list[Query]:
        result = await self.session.execute(
            select(Query).where(Query.status == status)
        )
        return list(result.scalars().all())
    
    async def get_tenant_queries(self, tenant_id: UUID, limit: int = 100) -> list[Query]:
        result = await self.session.execute(
            select(Query)
            .where(Query.tenant_id == tenant_id)
            .order_by(desc(Query.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())