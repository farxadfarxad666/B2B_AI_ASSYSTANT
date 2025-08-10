from sqlalchemy import Column, String, DateTime, Integer, Text, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from infrastructure.database.base import Base
from datetime import datetime
import uuid


class SchemaModel(Base):
    """SQLAlchemy model for SchemaInfo entity."""
    
    __tablename__ = "schemas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    connection_id = Column(UUID(as_uuid=True), ForeignKey("customer_connections.id"), nullable=False)
    name = Column(String(255), nullable=False)
    scanned_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    connection = relationship("ConnectionModel", backref="schemas")


class TableModel(Base):
    """SQLAlchemy model for TableInfo entity."""
    
    __tablename__ = "tables"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schema_id = Column(UUID(as_uuid=True), ForeignKey("schemas.id"), nullable=False)
    name = Column(String(255), nullable=False)
    row_count = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    sample_data = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    schema = relationship("SchemaModel", backref="tables")


class ColumnModel(Base):
    """SQLAlchemy model for ColumnInfo entity."""
    
    __tablename__ = "columns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    table_id = Column(UUID(as_uuid=True), ForeignKey("tables.id"), nullable=False)
    name = Column(String(255), nullable=False)
    data_type = Column(String(100), nullable=False)
    is_nullable = Column(Boolean, default=True)
    is_primary_key = Column(Boolean, default=False)
    is_foreign_key = Column(Boolean, default=False)
    pii_tag = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    sample_values = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    table = relationship("TableModel", backref="columns")