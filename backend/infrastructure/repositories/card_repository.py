from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from infrastructure.database.models.card_model import CardModel
from typing import Optional, List, Dict, Any
from uuid import UUID
import structlog

logger = structlog.get_logger()


class CardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        name: str,
        collection_id: int,
        owner_user_id: UUID,
        datasource_id: str,
        sql: str,
        params_json: Optional[Dict[str, Any]],
        viz_spec_json: Dict[str, Any],
        nl_prompt: Optional[str]
    ) -> CardModel:
        """Create a new card."""
        # Check for duplicate name in collection and append suffix if needed
        final_name = await self._get_unique_name(name, collection_id)
        
        card = CardModel(
            name=final_name,
            collection_id=collection_id,
            owner_user_id=owner_user_id,
            datasource_id=datasource_id,
            sql=sql,
            params_json=params_json,
            viz_spec_json=viz_spec_json,
            nl_prompt=nl_prompt
        )
        self.session.add(card)
        await self.session.commit()
        await self.session.refresh(card)
        return card

    async def get_by_id(self, card_id: int) -> Optional[CardModel]:
        """Get card by ID."""
        result = await self.session.execute(
            select(CardModel).where(CardModel.id == card_id)
        )
        return result.scalar_one_or_none()

    async def get_by_collection(self, collection_id: int) -> List[CardModel]:
        """Get all cards in a collection."""
        result = await self.session.execute(
            select(CardModel)
            .where(CardModel.collection_id == collection_id)
            .order_by(CardModel.created_at.desc())
        )
        return result.scalars().all()

    async def _get_unique_name(self, base_name: str, collection_id: int) -> str:
        """Get a unique name by appending suffix if needed."""
        result = await self.session.execute(
            select(func.count(CardModel.id))
            .where(
                CardModel.collection_id == collection_id,
                CardModel.name.like(f"{base_name}%")
            )
        )
        count = result.scalar()
        
        if count == 0:
            return base_name
        
        # Check exact match first
        result = await self.session.execute(
            select(CardModel)
            .where(
                CardModel.collection_id == collection_id,
                CardModel.name == base_name
            )
        )
        
        if result.scalar_one_or_none() is None:
            return base_name
        
        # Find next available suffix
        suffix = 2
        while True:
            candidate_name = f"{base_name} ({suffix})"
            result = await self.session.execute(
                select(CardModel)
                .where(
                    CardModel.collection_id == collection_id,
                    CardModel.name == candidate_name
                )
            )
            
            if result.scalar_one_or_none() is None:
                return candidate_name
            
            suffix += 1