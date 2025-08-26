from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from infrastructure.database.base import Base
from datetime import datetime
import uuid


class ConnectionModel(Base):
    """SQLAlchemy model for database connection entity."""
    
    __tablename__ = "database_connections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    name = Column(String(255), nullable=False)
    connection_type = Column(String(50), nullable=False)
    database_type = Column(String(50), nullable=False)
    host = Column(String(255), nullable=False)
    port = Column(Integer, nullable=False)
    database_name = Column(String(255), nullable=False)
    username = Column(String(255), nullable=False)
    password = Column(String(255), nullable=True)
    password_encrypted = Column(Text, nullable=False)
    schema_name = Column(String(255), nullable=True)
    ssl_mode = Column(String(50), default="prefer")
    encrypted_credentials = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    last_scan_at = Column(DateTime, nullable=True)
    status = Column(String(50), default="active")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    tenant = relationship("TenantModel", backref="connections")