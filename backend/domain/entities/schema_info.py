from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional, List


class SchemaInfo:
    """Schema information entity."""
    
    def __init__(
        self,
        connection_id: UUID,
        name: str,
        id: Optional[UUID] = None,
        scanned_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.connection_id = connection_id
        self.name = name
        self.scanned_at = scanned_at
        self.created_at = created_at or datetime.utcnow()
    
    def mark_as_scanned(self):
        """Mark schema as scanned."""
        self.scanned_at = datetime.utcnow()


class TableInfo:
    """Table information entity."""
    
    def __init__(
        self,
        schema_id: UUID,
        name: str,
        row_count: Optional[int] = None,
        description: Optional[str] = None,
        sample_data: Optional[str] = None,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.schema_id = schema_id
        self.name = name
        self.row_count = row_count
        self.description = description
        self.sample_data = sample_data
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def update_stats(self, row_count: int, sample_data: str):
        """Update table statistics."""
        self.row_count = row_count
        self.sample_data = sample_data
        self.updated_at = datetime.utcnow()
    
    def set_description(self, description: str):
        """Set table description."""
        self.description = description
        self.updated_at = datetime.utcnow()


class ColumnInfo:
    """Column information entity."""
    
    def __init__(
        self,
        table_id: UUID,
        name: str,
        data_type: str,
        is_nullable: bool = True,
        is_primary_key: bool = False,
        is_foreign_key: bool = False,
        pii_tag: Optional[str] = None,
        description: Optional[str] = None,
        sample_values: Optional[str] = None,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.table_id = table_id
        self.name = name
        self.data_type = data_type
        self.is_nullable = is_nullable
        self.is_primary_key = is_primary_key
        self.is_foreign_key = is_foreign_key
        self.pii_tag = pii_tag
        self.description = description
        self.sample_values = sample_values
        self.created_at = created_at or datetime.utcnow()
    
    def classify_as_pii(self, pii_tag: str):
        """Classify column as containing PII data."""
        self.pii_tag = pii_tag
    
    def set_sample_values(self, sample_values: str):
        """Set sample values for the column."""
        self.sample_values = sample_values