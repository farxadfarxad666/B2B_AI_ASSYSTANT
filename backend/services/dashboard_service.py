from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
from datetime import datetime
import structlog
from infrastructure.repositories.collection_repository import CollectionRepository
from infrastructure.repositories.dashboard_repository import DashboardRepository  
from infrastructure.repositories.card_repository import CardRepository
from infrastructure.repositories.dashboard_tile_repository import DashboardTileRepository
from services.query_service import QueryService
from services.cache_service import cache_service
from shared.exceptions.base import BusinessLogicException
from infrastructure.database.models import CollectionModel, DashboardModel, CardModel, DashboardTileModel

logger = structlog.get_logger()


class DashboardService:
    def __init__(
        self,
        collection_repo: CollectionRepository,
        dashboard_repo: DashboardRepository,
        card_repo: CardRepository,
        tile_repo: DashboardTileRepository,
        query_service: QueryService
    ):
        self.collection_repo = collection_repo
        self.dashboard_repo = dashboard_repo
        self.card_repo = card_repo
        self.tile_repo = tile_repo
        self.query_service = query_service

    async def ensure_personal_collection(self, user_id: UUID, tenant_id: UUID) -> int:
        """Ensure user has a personal collection and return its ID."""
        collection = await self.collection_repo.get_user_personal_collection(user_id, tenant_id)
        return collection.id

    async def create_card(
        self,
        user_id: UUID,
        tenant_id: UUID,
        name: str,
        collection_id: int,
        datasource_id: str,
        sql: str,
        params: Optional[Dict[str, Any]],
        viz_spec: Dict[str, Any],
        nl_prompt: Optional[str] = None
    ) -> CardModel:
        """Create a new card."""
        # Verify collection ownership with tenant isolation
        collection = await self.collection_repo.get_by_id(collection_id, user_id, tenant_id)
        if not collection:
            raise BusinessLogicException("Collection not found or access denied")

        # Validate SQL is parameterized (basic check)
        if not sql or ("'" in sql and ":" not in sql):
            raise BusinessLogicException("SQL must be parameterized with : placeholders")

        card = await self.card_repo.create(
            name=name,
            collection_id=collection_id,
            owner_user_id=user_id,
            datasource_id=datasource_id,
            sql=sql,
            params_json=params,
            viz_spec_json=viz_spec,
            nl_prompt=nl_prompt
        )

        logger.info("Card created", card_id=card.id, user_id=user_id, tenant_id=tenant_id)
        return card

    async def get_dashboards_by_collection(self, user_id: UUID, tenant_id: UUID, collection_id: int) -> List[DashboardModel]:
        """Get dashboards in a collection owned by user."""
        # Verify collection ownership
        collection = await self.collection_repo.get_by_id(collection_id, user_id, tenant_id)
        if not collection or collection.owner_user_id != user_id:
            raise BusinessLogicException("Collection not found or access denied")

        return await self.dashboard_repo.get_by_collection(collection_id)

    async def create_dashboard(self, user_id: UUID, name: str, collection_id: int) -> DashboardModel:
        """Create a new dashboard."""
        # Verify collection ownership
        collection = await self.collection_repo.get_by_id(collection_id)
        if not collection or collection.owner_user_id != user_id:
            raise BusinessLogicException("Collection not found or access denied")

        dashboard = await self.dashboard_repo.create(
            name=name,
            collection_id=collection_id,
            owner_user_id=user_id
        )

        logger.info("Dashboard created", dashboard_id=dashboard.id, user_id=user_id)
        return dashboard

    async def add_tile_to_dashboard(
        self,
        user_id: UUID,
        dashboard_id: int,
        card_id: int,
        layout_w: int = 6,
        layout_h: int = 8,
        layout_x: Optional[int] = None,
        layout_y: Optional[int] = None
    ) -> DashboardTileModel:
        """Add a card as a tile to a dashboard."""
        # Verify dashboard ownership
        dashboard = await self.dashboard_repo.get_by_id(dashboard_id)
        if not dashboard or dashboard.owner_user_id != user_id:
            raise BusinessLogicException("Dashboard not found or access denied")

        # Verify card ownership
        card = await self.card_repo.get_by_id(card_id)
        if not card or card.owner_user_id != user_id:
            raise BusinessLogicException("Card not found or access denied")

        # Auto-position if not specified
        if layout_x is None or layout_y is None:
            layout_x, layout_y = await self.tile_repo.find_next_position(
                dashboard_id, layout_w, layout_h
            )

        tile = await self.tile_repo.create(
            dashboard_id=dashboard_id,
            card_id=card_id,
            layout_x=layout_x,
            layout_y=layout_y,
            layout_w=layout_w,
            layout_h=layout_h
        )

        logger.info("Tile added to dashboard", 
                   tile_id=tile.id, dashboard_id=dashboard_id, card_id=card_id)
        return tile

    async def run_card(
        self,
        user_id: UUID,
        card_id: int,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a card and return results with caching."""
        # Verify card ownership
        card = await self.card_repo.get_by_id(card_id)
        if not card or card.owner_user_id != user_id:
            raise BusinessLogicException("Card not found or access denied")

        # Merge provided params with card defaults
        final_params = card.params_json or {}
        if params:
            final_params.update(params)

        # Check cache first
        cache_ttl = card.viz_spec_json.get("cache_ttl_seconds", 300)
        if cache_ttl > 0:
            cached_result = await cache_service.get_card_result(card_id, final_params)
            if cached_result:
                logger.info("Returning cached result for card", card_id=card_id)
                return {
                    "columns": cached_result.get("columns", []),
                    "rows": cached_result.get("rows", []),
                    "viz_spec": card.viz_spec_json,
                    "cached": True,
                    "cached_at": cached_result.get("_cached_at")
                }

        # Execute the query using existing query service
        try:
            result = await self.query_service.execute_sql(
                datasource_id=card.datasource_id,
                sql=card.sql,
                params=final_params
            )

            execution_result = {
                "columns": result.get("columns", []),
                "rows": result.get("rows", []),
                "viz_spec": card.viz_spec_json,
                "cached": False
            }

            # Cache the result if TTL > 0
            if cache_ttl > 0:
                await cache_service.set_card_result(
                    card_id, 
                    final_params, 
                    execution_result, 
                    cache_ttl
                )

            return execution_result
            
        except Exception as e:
            logger.error("Card execution failed", card_id=card_id, error=str(e))
            raise BusinessLogicException(f"Card execution failed: {str(e)}")

    async def save_from_chat_viz_spec(
        self,
        user_id: UUID,
        tenant_id: UUID,
        viz_spec: Dict[str, Any]
    ) -> CardModel:
        """Save a card from chat visualization specification."""
        # Ensure personal collection exists
        collection_id = await self.ensure_personal_collection(user_id, tenant_id)

        # Extract card data from viz_spec
        name = viz_spec.get("title", "Untitled Chart")
        datasource_id = viz_spec.get("datasource_id")
        sql = viz_spec.get("sql")
        params = viz_spec.get("params")
        nl_prompt = viz_spec.get("description")

        if not datasource_id or not sql:
            raise BusinessLogicException("Invalid viz_spec: missing datasource_id or sql")

        return await self.create_card(
            user_id=user_id,
            tenant_id=tenant_id,
            name=name,
            collection_id=collection_id,
            datasource_id=datasource_id,
            sql=sql,
            params=params,
            viz_spec=viz_spec,
            nl_prompt=nl_prompt
        )

    async def add_to_dashboard_from_chat(
        self,
        user_id: UUID,
        tenant_id: UUID,
        viz_spec: Dict[str, Any],
        dashboard_id: Optional[int] = None,
        dashboard_name: Optional[str] = None
    ) -> Tuple[CardModel, DashboardTileModel]:
        """Add a chart from chat to dashboard (create card and tile)."""
        # First save as card
        card = await self.save_from_chat_viz_spec(user_id, tenant_id, viz_spec)

        # Handle dashboard creation or selection
        if dashboard_id:
            # Use existing dashboard
            dashboard = await self.dashboard_repo.get_by_id(dashboard_id)
            if not dashboard or dashboard.owner_user_id != user_id:
                raise BusinessLogicException("Dashboard not found or access denied")
        elif dashboard_name:
            # Create new dashboard
            collection_id = await self.ensure_personal_collection(user_id, tenant_id)
            dashboard = await self.create_dashboard(user_id, tenant_id, dashboard_name, collection_id)
        else:
            raise BusinessLogicException("Must specify either dashboard_id or dashboard_name")

        # Add card as tile to dashboard
        tile = await self.add_tile_to_dashboard(
            user_id=user_id,
            tenant_id=tenant_id,
            dashboard_id=dashboard.id,
            card_id=card.id
        )

        return card, tile

    async def get_dashboard_tiles(self, user_id: UUID, dashboard_id: int) -> List[DashboardTileModel]:
        """Get all tiles in a dashboard."""
        # Verify dashboard ownership
        dashboard = await self.dashboard_repo.get_by_id(dashboard_id)
        if not dashboard or dashboard.owner_user_id != user_id:
            raise BusinessLogicException("Dashboard not found or access denied")

        return await self.tile_repo.get_by_dashboard(dashboard_id)

    async def get_card(self, user_id: UUID, card_id: int) -> CardModel:
        """Get a card by ID."""
        card = await self.card_repo.get_by_id(card_id)
        if not card or card.owner_user_id != user_id:
            raise BusinessLogicException("Card not found or access denied")

        return card