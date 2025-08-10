from domain.repositories.connection_repository import ConnectionRepository
from domain.entities.customer_connection import CustomerConnection
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID


class ConnectionRepositoryImpl(ConnectionRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, CustomerConnection)
    
    async def get_by_tenant(self, tenant_id: UUID) -> list[CustomerConnection]:
        result = await self.session.execute(
            select(CustomerConnection).where(CustomerConnection.tenant_id == tenant_id)
        )
        return list(result.scalars().all())
    
    async def get_active_connections(self, tenant_id: UUID) -> list[CustomerConnection]:
        result = await self.session.execute(
            select(CustomerConnection).where(
                CustomerConnection.tenant_id == tenant_id,
                CustomerConnection.is_active == True,
                CustomerConnection.status == "active"
            )
        )
        return list(result.scalars().all())