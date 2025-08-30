from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.collection_repository import CollectionRepository
from infrastructure.repositories.dashboard_repository import DashboardRepository
from infrastructure.repositories.card_repository import CardRepository
from infrastructure.repositories.dashboard_tile_repository import DashboardTileRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from services.dashboard_service import DashboardService
from services.collection_service import CollectionService
from services.query_service import QueryService
from presentation.schemas.dashboard_schemas import (
    CollectionResponse,
    CreateDashboardRequest,
    DashboardResponse,
    CreateCardRequest,
    CardResponse,
    AddTileRequest,
    TileResponse,
    RunCardRequest,
    RunCardResponse,
    VizSpecResponse
)
from presentation.api.auth_controller import get_current_user
from typing import List, Dict, Any, Optional
from uuid import UUID
import structlog

logger = structlog.get_logger()
dashboard_router = APIRouter(prefix="", tags=["dashboard"])


async def get_collection_service(db: AsyncSession = Depends(get_internal_db)) -> CollectionService:
    """Dependency to get collection service."""
    collection_repo = CollectionRepository(db)
    dashboard_repo = DashboardRepository(db)
    card_repo = CardRepository(db)
    tile_repo = DashboardTileRepository(db)
    
    return CollectionService(
        collection_repo,
        dashboard_repo,
        card_repo,
        tile_repo
    )

async def get_dashboard_service(db: AsyncSession = Depends(get_internal_db)) -> DashboardService:
    """Dependency to get dashboard service."""
    from infrastructure.external_services.llm_service import LLMService
    
    connection_repo = ConnectionRepository(db)
    llm_service = LLMService()
    
    return DashboardService(
        connection_repo,
        llm_service
    )


@dashboard_router.post("/collections/ensure-personal")
async def ensure_personal_collection(
    current_user = Depends(get_current_user),
    collection_service: CollectionService = Depends(get_collection_service)
):
    """Ensure user has a personal collection."""
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        collection_id = await collection_service.ensure_personal_collection(user_id, tenant_id)
        
        return {"collection_id": collection_id}
        
    except Exception as e:
        logger.error("Ensure personal collection failed", 
                    user_id=current_user.user_id, 
                    tenant_id=current_user.tenant_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to ensure personal collection"
        )


@dashboard_router.post("/cards", response_model=CardResponse)
async def create_card(
    request: CreateCardRequest,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Create a new card."""
    try:
        user_id = current_user.user_id
        
        card = await dashboard_service.create_card(
            user_id=user_id,
            name=request.name,
            collection_id=request.collection_id,
            datasource_id=request.datasource_id,
            sql=request.sql,
            params=request.params,
            viz_spec=request.viz_spec,
            nl_prompt=request.nl_prompt
        )
        
        return CardResponse(
            id=card.id,
            name=card.name,
            collection_id=card.collection_id,
            owner_user_id=card.owner_user_id,
            datasource_id=card.datasource_id,
            sql=card.sql,
            params=card.params_json,
            viz_spec=card.viz_spec_json,
            nl_prompt=card.nl_prompt,
            created_at=card.created_at
        )
        
    except Exception as e:
        logger.error("Create card failed", 
                    user_id=current_user.user_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create card: {str(e)}"
        )


@dashboard_router.get("/dashboards")
async def list_dashboards(
    collection_id: int,
    current_user = Depends(get_current_user),
    collection_service: CollectionService = Depends(get_collection_service)
):
    """List dashboards in a collection."""
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        
        dashboards = await collection_service.list_dashboards(
            collection_id, user_id, tenant_id
        )
        
        return [
            {
                "id": d.id,
                "name": d.name
            }
            for d in dashboards
        ]
        
    except Exception as e:
        logger.error("List dashboards failed", 
                    user_id=current_user.user_id, 
                    collection_id=collection_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to list dashboards: {str(e)}"
        )


@dashboard_router.post("/dashboards", response_model=DashboardResponse)
async def create_dashboard(
    request: CreateDashboardRequest,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Create a new dashboard."""
    try:
        user_id = current_user.user_id
        
        dashboard = await dashboard_service.create_dashboard(
            user_id=user_id,
            name=request.name,
            collection_id=request.collection_id
        )
        
        return DashboardResponse(
            id=dashboard.id,
            name=dashboard.name,
            collection_id=dashboard.collection_id,
            owner_user_id=dashboard.owner_user_id,
            created_at=dashboard.created_at
        )
        
    except Exception as e:
        logger.error("Create dashboard failed", 
                    user_id=current_user.user_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create dashboard: {str(e)}"
        )


@dashboard_router.post("/dashboards/{dashboard_id}/tiles", response_model=TileResponse)
async def add_tile_to_dashboard(
    dashboard_id: int,
    request: AddTileRequest,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Add a tile to a dashboard."""
    try:
        user_id = current_user.user_id
        
        layout_w = 6
        layout_h = 8
        layout_x = None
        layout_y = None
        
        if request.layout:
            layout_w = request.layout.w
            layout_h = request.layout.h
            layout_x = request.layout.x
            layout_y = request.layout.y
        
        tile = await dashboard_service.add_tile_to_dashboard(
            user_id=user_id,
            dashboard_id=dashboard_id,
            card_id=request.card_id,
            layout_w=layout_w,
            layout_h=layout_h,
            layout_x=layout_x,
            layout_y=layout_y
        )
        
        return TileResponse(
            id=tile.id,
            dashboard_id=tile.dashboard_id,
            card_id=tile.card_id,
            layout_x=tile.layout_x,
            layout_y=tile.layout_y,
            layout_w=tile.layout_w,
            layout_h=tile.layout_h,
            created_at=tile.created_at
        )
        
    except Exception as e:
        logger.error("Add tile failed", 
                    user_id=current_user.user_id, 
                    dashboard_id=dashboard_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add tile: {str(e)}"
        )


@dashboard_router.post("/cards/{card_id}/run", response_model=RunCardResponse)
async def run_card(
    card_id: int,
    request: RunCardRequest,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Execute a card and return results."""
    try:
        user_id = current_user.user_id
        
        result = await dashboard_service.run_card(
            user_id=user_id,
            card_id=card_id,
            params=request.params
        )
        
        return RunCardResponse(
            columns=result["columns"],
            rows=result["rows"],
            viz_spec=result["viz_spec"]
        )
        
    except Exception as e:
        logger.error("Run card failed", 
                    user_id=current_user.user_id, 
                    card_id=card_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to run card: {str(e)}"
        )


@dashboard_router.post("/chat/save-as-card", response_model=CardResponse)
async def save_as_card_from_chat(
    viz_spec: Dict[str, Any],
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Save a chart from chat as a card."""
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        
        card = await dashboard_service.save_from_chat_viz_spec(user_id, tenant_id, viz_spec)
        
        return CardResponse(
            id=card.id,
            name=card.name,
            collection_id=card.collection_id,
            owner_user_id=card.owner_user_id,
            datasource_id=card.datasource_id,
            sql=card.sql,
            params=card.params_json,
            viz_spec=card.viz_spec_json,
            nl_prompt=card.nl_prompt,
            created_at=card.created_at
        )
        
    except Exception as e:
        logger.error("Save as card from chat failed", 
                    user_id=current_user.user_id, 
                    tenant_id=current_user.get("tenant_id"),
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to save as card: {str(e)}"
        )


@dashboard_router.get("/dashboards/{dashboard_id}/tiles")
async def get_dashboard_tiles(
    dashboard_id: int,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Get all tiles in a dashboard."""
    try:
        user_id = current_user.user_id
        
        tiles = await dashboard_service.get_dashboard_tiles(user_id, dashboard_id)
        
        return [
            TileResponse(
                id=tile.id,
                dashboard_id=tile.dashboard_id,
                card_id=tile.card_id,
                layout_x=tile.layout_x,
                layout_y=tile.layout_y,
                layout_w=tile.layout_w,
                layout_h=tile.layout_h,
                created_at=tile.created_at
            )
            for tile in tiles
        ]
        
    except Exception as e:
        logger.error("Get dashboard tiles failed", 
                    user_id=current_user.user_id, 
                    dashboard_id=dashboard_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to get dashboard tiles: {str(e)}"
        )


@dashboard_router.get("/cards/{card_id}", response_model=CardResponse)
async def get_card(
    card_id: int,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Get a card by ID."""
    try:
        user_id = current_user.user_id
        
        card = await dashboard_service.get_card(user_id, card_id)
        
        return CardResponse(
            id=card.id,
            name=card.name,
            collection_id=card.collection_id,
            owner_user_id=card.owner_user_id,
            datasource_id=card.datasource_id,
            sql=card.sql,
            params=card.params_json,
            viz_spec=card.viz_spec_json,
            nl_prompt=card.nl_prompt,
            created_at=card.created_at
        )
        
    except Exception as e:
        logger.error("Get card failed", 
                    user_id=current_user.user_id, 
                    card_id=card_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Card not found: {str(e)}"
        )


@dashboard_router.post("/chat/add-to-dashboard")
async def add_to_dashboard_from_chat(
    viz_spec: Dict[str, Any],
    dashboard_id: Optional[int] = None,
    dashboard_name: Optional[str] = None,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Add a chart from chat to a dashboard."""
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        
        card, tile = await dashboard_service.add_to_dashboard_from_chat(
            user_id=user_id,
            tenant_id=tenant_id,
            viz_spec=viz_spec,
            dashboard_id=dashboard_id,
            dashboard_name=dashboard_name
        )
        
        return {
            "card_id": card.id,
            "tile_id": tile.id,
            "dashboard_id": tile.dashboard_id,
            "message": f"Added to dashboard"
        }
        
    except Exception as e:
        logger.error("Add to dashboard from chat failed", 
                    user_id=current_user.user_id, 
                    tenant_id=current_user.get("tenant_id"),
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add to dashboard: {str(e)}"
        )


@dashboard_router.post("/cards/{card_id}/refresh")
async def refresh_card_cache(
    card_id: int,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Refresh (invalidate) cache for a card."""
    try:
        user_id = current_user.user_id
        
        # Verify card ownership
        await dashboard_service.get_card(user_id, card_id)
        
        # Invalidate cache
        from services.cache_service import cache_service
        success = await cache_service.invalidate_card_cache(card_id)
        
        return {
            "card_id": card_id,
            "cache_cleared": success,
            "message": "Card cache refreshed successfully" if success else "Failed to clear cache"
        }
        
    except Exception as e:
        logger.error("Refresh card cache failed", 
                    user_id=current_user.user_id, 
                    card_id=card_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to refresh card cache: {str(e)}"
        )


@dashboard_router.delete("/dashboards/{dashboard_id}/tiles/{tile_id}")
async def delete_tile(
    dashboard_id: int,
    tile_id: int,
    current_user = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
):
    """Delete a tile from a dashboard."""
    try:
        user_id = current_user.user_id
        
        # Delete the tile
        success = await dashboard_service.delete_tile(user_id, dashboard_id, tile_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tile not found or you don't have permission to delete it"
            )
        
        return {"message": "Tile deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Delete tile failed", 
                    user_id=current_user.user_id, 
                    dashboard_id=dashboard_id,
                    tile_id=tile_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete tile: {str(e)}"
        )


@dashboard_router.get("/cache/stats")
async def get_cache_stats(
    current_user: dict = Depends(get_current_user)
):
    """Get cache statistics."""
    try:
        from services.cache_service import cache_service
        stats = await cache_service.get_cache_stats()
        
        return {
            "cache_stats": stats,
            "user_id": current_user.user_id
        }
        
    except Exception as e:
        logger.error("Get cache stats failed", 
                    user_id=current_user.user_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cache stats"
        )