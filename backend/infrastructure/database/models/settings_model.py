"""
Settings Model for Database
"""

from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, Integer, ForeignKey, 
    UniqueConstraint, Index, Enum as SQLEnum, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from infrastructure.database.base import Base
import uuid
import enum


class SettingsLevel(str, enum.Enum):
    """Settings level enum"""
    USER = "user"
    TENANT = "tenant"
    SYSTEM = "system"


class SettingsCategory(str, enum.Enum):
    """Settings category enum"""
    # Core System Settings
    GENERAL = "general"
    SECURITY = "security"
    PERFORMANCE = "performance"
    AI_MODELS = "ai_models"
    
    # Query & Data Settings
    QUERY_EXECUTION = "query_execution"
    DATA_GOVERNANCE = "data_governance"
    CACHING = "caching"
    
    # Integration Settings
    INTEGRATIONS = "integrations"
    NOTIFICATIONS = "notifications"
    WEBHOOKS = "webhooks"
    
    # UI/UX Settings
    APPEARANCE = "appearance"
    DASHBOARDS = "dashboards"
    VISUALIZATIONS = "visualizations"
    
    # Monitoring & Compliance
    MONITORING = "monitoring"
    AUDIT = "audit"
    COMPLIANCE = "compliance"
    
    # Advanced Features
    MACHINE_LEARNING = "machine_learning"
    NATURAL_LANGUAGE = "natural_language"
    FEDERATION = "federation"


class SettingsModel(Base):
    """Settings model for storing configuration at different levels"""
    __tablename__ = "settings"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Settings identification
    level = Column(SQLEnum(SettingsLevel), nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)  # user_id, tenant_id, or system UUID
    category = Column(SQLEnum(SettingsCategory), nullable=False)
    
    # Settings data (JSON for flexibility)
    settings_data = Column(JSON, nullable=False, default={})
    
    # Metadata
    is_active = Column(Boolean, default=True)
    is_inherited = Column(Boolean, default=False)
    version = Column(Integer, default=1)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(UUID(as_uuid=True), nullable=True)
    updated_by = Column(UUID(as_uuid=True), nullable=True)
    
    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint('level', 'entity_id', 'category', name='uq_settings_level_entity_category'),
        Index('ix_settings_level_entity', 'level', 'entity_id'),
        Index('ix_settings_category', 'category'),
        Index('ix_settings_is_active', 'is_active'),
    )


class SettingsHistoryModel(Base):
    """History model for tracking settings changes"""
    __tablename__ = "settings_history"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Reference to settings
    settings_id = Column(UUID(as_uuid=True), ForeignKey('settings.id', ondelete='CASCADE'), nullable=False)
    
    # Change details
    old_value = Column(JSON, nullable=False)
    new_value = Column(JSON, nullable=False)
    changes = Column(JSON, nullable=False)  # Computed diff
    
    # Metadata
    changed_by = Column(UUID(as_uuid=True), nullable=False)
    change_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes
    __table_args__ = (
        Index('ix_settings_history_settings_id', 'settings_id'),
        Index('ix_settings_history_changed_by', 'changed_by'),
        Index('ix_settings_history_created_at', 'created_at'),
    )


class SettingsDefaultsModel(Base):
    """Model for storing default settings values"""
    __tablename__ = "settings_defaults"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Default identification
    level = Column(SQLEnum(SettingsLevel), nullable=False)
    category = Column(SQLEnum(SettingsCategory), nullable=False)
    
    # Default values
    default_values = Column(JSON, nullable=False)
    
    # Metadata
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint('level', 'category', name='uq_settings_defaults_level_category'),
        Index('ix_settings_defaults_level', 'level'),
        Index('ix_settings_defaults_category', 'category'),
    )