from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload, joinedload
from infrastructure.database.models.collection_model import CollectionModel
from infrastructure.database.models.user_model import UserModel
from typing import Optional, List
from uuid import UUID
import structlog

logger = structlog.get_logger()


class CollectionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, name: str, owner_user_id: UUID, is_personal: bool = True) -> CollectionModel:
        """Create a new collection."""
        collection = CollectionModel(
            name=name,
            owner_user_id=owner_user_id,
            is_personal=is_personal
        )
        self.session.add(collection)
        await self.session.commit()
        await self.session.refresh(collection)
        return collection

    async def get_by_id(self, collection_id: int, user_id: UUID, tenant_id: UUID) -> Optional[CollectionModel]:
        """Get collection by ID with tenant isolation."""
        result = await self.session.execute(
            select(CollectionModel)
            .join(UserModel, CollectionModel.owner_user_id == UserModel.id)
            .where(and_(
                CollectionModel.id == collection_id,
                CollectionModel.owner_user_id == user_id,
                UserModel.tenant_id == tenant_id
            ))
        )
        return result.scalar_one_or_none()

    async def get_user_personal_collection(self, user_id: UUID, tenant_id: UUID) -> Optional[CollectionModel]:
        """Get or create user's personal collection with tenant isolation."""
        result = await self.session.execute(
            select(CollectionModel)
            .join(UserModel, CollectionModel.owner_user_id == UserModel.id)
            .where(and_(
                CollectionModel.owner_user_id == user_id,
                CollectionModel.is_personal == True,
                UserModel.tenant_id == tenant_id
            ))
        )
        collection = result.scalar_one_or_none()
        
        if not collection:
            collection = await self.create(
                name="Personal Collection",
                owner_user_id=user_id,
                is_personal=True
            )
        
        return collection

    async def get_user_collections(self, user_id: UUID, tenant_id: UUID) -> List[CollectionModel]:
        """Get all collections owned by user with tenant isolation."""
        result = await self.session.execute(
            select(CollectionModel)
            .join(UserModel, CollectionModel.owner_user_id == UserModel.id)
            .where(and_(
                CollectionModel.owner_user_id == user_id,
                UserModel.tenant_id == tenant_id
            ))
            .order_by(CollectionModel.created_at.desc())
        )
        return result.scalars().all()