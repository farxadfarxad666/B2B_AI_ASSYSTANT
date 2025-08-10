from domain.repositories.tenant_repository import TenantRepository
from domain.entities.tenant import Tenant
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional


class TenantRepositoryImpl(TenantRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Tenant)
    
    async def find_by_name(self, name: str) -> Optional[Tenant]:
        result = await self.session.execute(
            select(Tenant).where(Tenant.name == name)
        )
        return result.scalar_one_or_none()
    
    async def get_active_tenants(self) -> list[Tenant]:
        result = await self.session.execute(
            select(Tenant).where(Tenant.is_active == True)
        )
        return list(result.scalars().all())