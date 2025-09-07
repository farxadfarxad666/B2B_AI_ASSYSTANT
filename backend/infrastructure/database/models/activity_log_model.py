from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from infrastructure.database.base import Base
import uuid


class ActivityLogModel(Base):
    """SQLAlchemy model for activity_logs table"""
    __tablename__ = 'activity_logs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey('tenants.id', ondelete='CASCADE'), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    activity_type = Column(String(50), nullable=False)
    activity_title = Column(String(255), nullable=False)
    activity_description = Column(Text, nullable=True)
    activity_metadata = Column(JSONB, nullable=True, default={})
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Relationships
    tenant = relationship("TenantModel", back_populates="activity_logs")
    user = relationship("UserModel", back_populates="activity_logs")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_activity_logs_tenant_id', 'tenant_id'),
        Index('idx_activity_logs_user_id', 'user_id'),
        Index('idx_activity_logs_activity_type', 'activity_type'),
        Index('idx_activity_logs_created_at', 'created_at'),
        Index('idx_activity_logs_tenant_created', 'tenant_id', 'created_at'),
    )
    
    def to_entity(self):
        """Convert SQLAlchemy model to domain entity"""
        from domain.entities.activity_log import ActivityLog, ActivityType
        
        # Convert string to ActivityType enum
        activity_type_enum = ActivityType(self.activity_type) if isinstance(self.activity_type, str) else self.activity_type
        
        return ActivityLog(
            id=self.id,
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            activity_type=activity_type_enum,
            activity_title=self.activity_title,
            activity_description=self.activity_description,
            metadata=self.activity_metadata,
            ip_address=self.ip_address,
            user_agent=self.user_agent,
            created_at=self.created_at
        )
    
    @classmethod
    def from_entity(cls, entity):
        """Create SQLAlchemy model from domain entity"""
        # Convert ActivityType enum to string
        activity_type_str = entity.activity_type.value if hasattr(entity.activity_type, 'value') else str(entity.activity_type)
        
        return cls(
            id=entity.id,
            tenant_id=entity.tenant_id,
            user_id=entity.user_id,
            activity_type=activity_type_str,
            activity_title=entity.activity_title,
            activity_description=entity.activity_description,
            activity_metadata=entity.metadata,
            ip_address=entity.ip_address,
            user_agent=entity.user_agent,
            created_at=entity.created_at
        )