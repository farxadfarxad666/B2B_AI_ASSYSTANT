from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from infrastructure.database.models.dashboard_model import DashboardModel
from typing import Optional, List
from uuid import UUID
import structlog

logger = structlog.get_logger()


class DashboardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, name: str, collection_id: int, owner_user_id: UUID) -> DashboardModel:
        """Create a new dashboard."""
        dashboard = DashboardModel(
            name=name,
            collection_id=collection_id,
            owner_user_id=owner_user_id
        )
        self.session.add(dashboard)
        await self.session.commit()
        await self.session.refresh(dashboard)
        return dashboard

    async def get_by_id(self, dashboard_id: int) -> Optional[DashboardModel]:
        """Get dashboard by ID with tiles."""
        result = await self.session.execute(
            select(DashboardModel)
            .options(selectinload(DashboardModel.tiles))
            .where(DashboardModel.id == dashboard_id)
        )
        return result.scalar_one_or_none()

    async def get_by_collection(self, collection_id: int) -> List[DashboardModel]:
        """Get all dashboards in a collection."""
        result = await self.session.execute(
            select(DashboardModel)
            .where(DashboardModel.collection_id == collection_id)
            .order_by(DashboardModel.created_at.desc())
        )
        return result.scalars().all()

    async def get_user_dashboards(self, user_id: UUID) -> List[DashboardModel]:
        """Get all dashboards owned by user."""
        result = await self.session.execute(
            select(DashboardModel)
            .where(DashboardModel.owner_user_id == user_id)
            .order_by(DashboardModel.created_at.desc())
        )
        return result.scalars().all()