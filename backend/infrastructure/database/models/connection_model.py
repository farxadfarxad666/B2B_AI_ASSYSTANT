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
    host = Column(String(255), nullable=True)
    port = Column(Integer, nullable=True)
    database_name = Column(String(255), nullable=True)
    username = Column(String(255), nullable=True)
    password = Column(String(255), nullable=True)
    password_encrypted = Column(Text, nullable=True)
    schema_name = Column(String(255), nullable=True)
    ssl_mode = Column(String(50), default="prefer")
    encrypted_credentials = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    last_scan_at = Column(DateTime, nullable=True)
    status = Column(String(50), default="active")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # MongoDB specific fields
    mongodb_connection_string = Column(Text, nullable=True)
    mongodb_auth_database = Column(String(255), nullable=True)
    
    # Supabase specific fields
    supabase_url = Column(Text, nullable=True)
    supabase_key = Column(Text, nullable=True)
    
    # Excel specific fields
    excel_file_path = Column(Text, nullable=True)
    excel_file_data = Column(Text, nullable=True)  # Will store as base64 encoded text
    excel_file_name = Column(String(255), nullable=True)
    excel_file_size = Column(Integer, nullable=True)
    
    tenant = relationship("TenantModel", backref="connections")