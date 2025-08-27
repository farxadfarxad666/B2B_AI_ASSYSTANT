"""
Collection Service - Handles collection operations
"""
from typing import Optional, List
from uuid import UUID
from infrastructure.repositories.collection_repository import CollectionRepository
from infrastructure.repositories.dashboard_repository import DashboardRepository
from infrastructure.repositories.card_repository import CardRepository
from infrastructure.repositories.dashboard_tile_repository import DashboardTileRepository
import structlog

logger = structlog.get_logger()


class CollectionService:
    """Service for managing collections, dashboards, and cards"""
    
    def __init__(
        self,
        collection_repo: CollectionRepository,
        dashboard_repo: DashboardRepository,
        card_repo: CardRepository,
        tile_repo: DashboardTileRepository
    ):
        self.collection_repo = collection_repo
        self.dashboard_repo = dashboard_repo
        self.card_repo = card_repo
        self.tile_repo = tile_repo
    
    async def ensure_personal_collection(self, user_id: UUID, tenant_id: UUID) -> int:
        """Ensure user has a personal collection, create if not exists"""
        try:
            # Try to get existing personal collection
            collection = await self.collection_repo.get_user_personal_collection(user_id, tenant_id)
            
            if collection:
                logger.info("Personal collection found", 
                           user_id=user_id, 
                           collection_id=collection.id)
                return collection.id
            
            # Create new personal collection
            collection = await self.collection_repo.create(
                name="My Collection",
                owner_user_id=user_id,
                is_personal=True
            )
            
            logger.info("Personal collection created", 
                       user_id=user_id, 
                       collection_id=collection.id)
            return collection.id
            
        except Exception as e:
            logger.error("Failed to ensure personal collection", 
                        user_id=user_id,
                        tenant_id=tenant_id,
                        error=str(e))
            raise
    
    async def list_dashboards(self, collection_id: int, user_id: UUID, tenant_id: UUID):
        """List all dashboards in a collection"""
        # Verify user has access to collection
        collection = await self.collection_repo.get_by_id(collection_id, user_id, tenant_id)
        if not collection:
            raise ValueError("Collection not found or access denied")
        
        return await self.dashboard_repo.get_by_collection(collection_id)
    
    async def create_dashboard(self, collection_id: int, name: str, user_id: UUID, tenant_id: UUID):
        """Create a new dashboard in a collection"""
        # Verify user has access to collection
        collection = await self.collection_repo.get_by_id(collection_id, user_id, tenant_id)
        if not collection:
            raise ValueError("Collection not found or access denied")
        
        return await self.dashboard_repo.create(
            name=name,
            collection_id=collection_id,
            owner_user_id=user_id
        )
    
    async def create_card(self, name: str, dataset_query: dict, display: str, 
                         visualization_settings: dict, created_by_id: UUID):
        """Create a new card"""
        return await self.card_repo.create(
            name=name,
            dataset_query=dataset_query,
            display=display,
            visualization_settings=visualization_settings,
            created_by_id=created_by_id
        )
    
    async def add_tile_to_dashboard(self, dashboard_id: int, card_id: int, 
                                   size_x: int, size_y: int, row: int, col: int):
        """Add a card as a tile to a dashboard"""
        return await self.tile_repo.create(
            dashboard_id=dashboard_id,
            card_id=card_id,
            size_x=size_x,
            size_y=size_y,
            row=row,
            col=col
        )