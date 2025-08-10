from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional
from shared.constants import DatabaseType


class CustomerConnection:
    """Customer database connection entity."""
    
    def __init__(
        self,
        tenant_id: UUID,
        name: str,
        database_type: DatabaseType,
        encrypted_credentials: str,
        is_active: bool = True,
        status: str = "active",
        id: Optional[UUID] = None,
        last_scan_at: Optional[datetime] = None,
        error_message: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.tenant_id = tenant_id
        self.name = name
        self.database_type = database_type
        self.encrypted_credentials = encrypted_credentials
        self.is_active = is_active
        self.status = status
        self.last_scan_at = last_scan_at
        self.error_message = error_message
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    def mark_as_scanned(self):
        """Mark connection as recently scanned."""
        self.last_scan_at = datetime.now()
        self.updated_at = datetime.now()
    
    def mark_as_error(self, error_message: str):
        """Mark connection as having an error."""
        self.status = "error"
        self.error_message = error_message
        self.is_active = False
        self.updated_at = datetime.now()
    
    def activate(self):
        """Activate connection and clear errors."""
        self.is_active = True
        self.status = "active"
        self.error_message = None
        self.updated_at = datetime.now()
    
    def deactivate(self):
        """Deactivate connection."""
        self.is_active = False
        self.status = "inactive"
        self.updated_at = datetime.now()