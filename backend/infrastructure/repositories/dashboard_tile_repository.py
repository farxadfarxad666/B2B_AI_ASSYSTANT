from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from infrastructure.database.models.dashboard_tile_model import DashboardTileModel
from typing import Optional, List, Tuple
import structlog

logger = structlog.get_logger()


class DashboardTileRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        dashboard_id: int,
        card_id: int,
        layout_x: int,
        layout_y: int,
        layout_w: int = 6,
        layout_h: int = 8
    ) -> DashboardTileModel:
        """Create a new dashboard tile."""
        tile = DashboardTileModel(
            dashboard_id=dashboard_id,
            card_id=card_id,
            layout_x=layout_x,
            layout_y=layout_y,
            layout_w=layout_w,
            layout_h=layout_h
        )
        self.session.add(tile)
        await self.session.commit()
        await self.session.refresh(tile)
        return tile

    async def get_by_id(self, tile_id: int) -> Optional[DashboardTileModel]:
        """Get tile by ID."""
        result = await self.session.execute(
            select(DashboardTileModel).where(DashboardTileModel.id == tile_id)
        )
        return result.scalar_one_or_none()

    async def get_by_dashboard(self, dashboard_id: int) -> List[DashboardTileModel]:
        """Get all tiles in a dashboard."""
        result = await self.session.execute(
            select(DashboardTileModel)
            .where(DashboardTileModel.dashboard_id == dashboard_id)
            .order_by(DashboardTileModel.layout_y, DashboardTileModel.layout_x)
        )
        return result.scalars().all()

    async def find_next_position(self, dashboard_id: int, width: int = 6, height: int = 8) -> Tuple[int, int]:
        """Find the next available position for a tile in a 12-column grid."""
        # Get all existing tiles for this dashboard
        tiles = await self.get_by_dashboard(dashboard_id)
        
        # Convert to a grid representation
        grid_positions = set()
        for tile in tiles:
            for y in range(tile.layout_y, tile.layout_y + tile.layout_h):
                for x in range(tile.layout_x, tile.layout_x + tile.layout_w):
                    grid_positions.add((x, y))
        
        # Find first available position that can fit the tile
        y = 0
        while True:
            for x in range(0, 13 - width):  # 12-column grid
                # Check if this position can fit the tile
                can_fit = True
                for dy in range(height):
                    for dx in range(width):
                        if (x + dx, y + dy) in grid_positions:
                            can_fit = False
                            break
                    if not can_fit:
                        break
                
                if can_fit:
                    return x, y
            
            y += 1
            
            # Safety check to prevent infinite loop
            if y > 100:  
                return 0, y

    async def update_position(
        self,
        tile_id: int,
        layout_x: int,
        layout_y: int,
        layout_w: int,
        layout_h: int
    ) -> Optional[DashboardTileModel]:
        """Update tile position and size."""
        result = await self.session.execute(
            select(DashboardTileModel).where(DashboardTileModel.id == tile_id)
        )
        tile = result.scalar_one_or_none()
        
        if tile:
            tile.layout_x = layout_x
            tile.layout_y = layout_y
            tile.layout_w = layout_w
            tile.layout_h = layout_h
            await self.session.commit()
            await self.session.refresh(tile)
        
        return tile

    async def delete(self, tile_id: int) -> bool:
        """Delete a tile."""
        result = await self.session.execute(
            select(DashboardTileModel).where(DashboardTileModel.id == tile_id)
        )
        tile = result.scalar_one_or_none()
        
        if tile:
            await self.session.delete(tile)
            await self.session.commit()
            return True
        
        return False