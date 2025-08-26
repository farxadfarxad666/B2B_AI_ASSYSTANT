from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..base import Base


class DashboardTileModel(Base):
    __tablename__ = "dashboard_tiles"
    
    id = Column(Integer, primary_key=True, index=True)
    dashboard_id = Column(Integer, ForeignKey("dashboards.id"), nullable=False)
    card_id = Column(Integer, ForeignKey("cards.id"), nullable=False)
    layout_x = Column(Integer, nullable=False)
    layout_y = Column(Integer, nullable=False)
    layout_w = Column(Integer, nullable=False, default=6)
    layout_h = Column(Integer, nullable=False, default=8)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    dashboard = relationship("DashboardModel", back_populates="tiles")
    card = relationship("CardModel", back_populates="tiles")