from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..base import Base


class DashboardModel(Base):
    __tablename__ = "dashboards"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    collection_id = Column(Integer, ForeignKey("collections.id"), nullable=False)
    owner_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    collection = relationship("CollectionModel", back_populates="dashboards")
    owner = relationship("UserModel", back_populates="dashboards")
    tiles = relationship("DashboardTileModel", back_populates="dashboard", cascade="all, delete-orphan")