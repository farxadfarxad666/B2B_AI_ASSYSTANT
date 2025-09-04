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
        connection_type: str,
        database_type: DatabaseType,
        host: Optional[str] = None,
        port: Optional[int] = None,
        database_name: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        schema_name: Optional[str] = None,
        ssl_mode: str = "prefer",
        encrypted_credentials: Optional[str] = None,
        is_active: bool = True,
        status: str = "active",
        id: Optional[UUID] = None,
        last_scan_at: Optional[datetime] = None,
        error_message: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None,
        excel_file_path: Optional[str] = None,
        excel_file_data: Optional[bytes] = None,
        mongodb_connection_string: Optional[str] = None,
        mongodb_auth_database: Optional[str] = None
    ):
        self.id = id or uuid4()
        self.tenant_id = tenant_id
        self.name = name
        self.connection_type = connection_type
        self.database_type = database_type
        self.host = host
        self.port = port
        self.database_name = database_name
        self.username = username
        self.password = password
        self.schema_name = schema_name
        self.ssl_mode = ssl_mode
        self.encrypted_credentials = encrypted_credentials
        self.is_active = is_active
        self.status = status
        self.last_scan_at = last_scan_at
        self.error_message = error_message
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        self.excel_file_path = excel_file_path
        self.excel_file_data = excel_file_data
        self.mongodb_connection_string = mongodb_connection_string
        self.mongodb_auth_database = mongodb_auth_database
    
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