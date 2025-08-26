from sqlalchemy import Column, String, DateTime, Text, Integer, Float, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from infrastructure.database.base import Base
from datetime import datetime
import uuid


class QueryModel(Base):
    """SQLAlchemy model for Query entity."""
    
    __tablename__ = "queries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    connection_id = Column(UUID(as_uuid=True), ForeignKey("database_connections.id"), nullable=True)
    
    question = Column(Text, nullable=False)
    query_text = Column(Text, nullable=True)
    generated_sql = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="pending")
    
    result = Column(JSON, nullable=True)
    result_preview = Column(Text, nullable=True)
    result_storage_url = Column(String(500), nullable=True)
    row_count = Column(Integer, nullable=True)
    execution_time = Column(Integer, nullable=True)
    execution_time_ms = Column(Float, nullable=True)
    
    error_message = Column(Text, nullable=True)
    llm_tokens_used = Column(Integer, nullable=True)
    llm_cost = Column(Float, nullable=True)
    cached = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    completed_at = Column(DateTime, nullable=True)
    
    tenant = relationship("TenantModel")
    user = relationship("UserModel")
    connection = relationship("ConnectionModel")