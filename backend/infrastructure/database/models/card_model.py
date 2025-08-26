from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..base import Base


class CardModel(Base):
    __tablename__ = "cards"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    collection_id = Column(Integer, ForeignKey("collections.id"), nullable=False)
    owner_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    datasource_id = Column(String(255), nullable=False)
    sql = Column(Text, nullable=False)
    params_json = Column(JSON, nullable=True)
    viz_spec_json = Column(JSON, nullable=False)
    nl_prompt = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    collection = relationship("CollectionModel", back_populates="cards")
    owner = relationship("UserModel", back_populates="cards")
    tiles = relationship("DashboardTileModel", back_populates="card")