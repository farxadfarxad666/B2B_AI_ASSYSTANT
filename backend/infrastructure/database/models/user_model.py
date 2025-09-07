from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from infrastructure.database.base import Base
from datetime import datetime
import uuid


class UserModel(Base):
    """SQLAlchemy model for User entity."""
    
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=True)  # Nullable for super_admin
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(50), nullable=False, default="user")
    is_active = Column(Boolean, default=True, index=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
    
    # Relationships
    tenant = relationship("TenantModel", backref="users")
    refresh_tokens = relationship("RefreshTokenModel", back_populates="user", cascade="all, delete-orphan")
    collections = relationship("CollectionModel", back_populates="owner", cascade="all, delete-orphan")
    dashboards = relationship("DashboardModel", back_populates="owner", cascade="all, delete-orphan")
    cards = relationship("CardModel", back_populates="owner", cascade="all, delete-orphan")
    activity_logs = relationship("ActivityLogModel", back_populates="user", cascade="all, delete-orphan")
    
    # Indexes for performance
    __table_args__ = (
        Index('ix_users_tenant_active', 'tenant_id', 'is_active'),
        Index('ix_users_email_active', 'email', 'is_active'),
    )