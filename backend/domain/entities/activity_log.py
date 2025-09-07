from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Optional, Dict, Any
from enum import Enum


class ActivityType(str, Enum):
    """Activity types for logging"""
    USER_REGISTERED = "user_registered"
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_UPDATED = "user_updated"
    USER_DELETED = "user_deleted"
    USER_ROLE_CHANGED = "user_role_changed"
    
    CONNECTION_ADDED = "connection_added"
    CONNECTION_UPDATED = "connection_updated"
    CONNECTION_DELETED = "connection_deleted"
    CONNECTION_TESTED = "connection_tested"
    
    QUERY_EXECUTED = "query_executed"
    QUERY_MILESTONE = "query_milestone"
    QUERY_FAILED = "query_failed"
    
    TENANT_CREATED = "tenant_created"
    TENANT_UPDATED = "tenant_updated"
    TENANT_DELETED = "tenant_deleted"
    
    SETTINGS_CHANGED = "settings_changed"
    EXPORT_GENERATED = "export_generated"
    IMPORT_COMPLETED = "import_completed"
    
    SYSTEM_ERROR = "system_error"
    SYSTEM_MAINTENANCE = "system_maintenance"


class ActivityLog:
    """ActivityLog domain entity - represents a logged activity or event"""
    
    def __init__(
        self,
        tenant_id: Optional[UUID],
        activity_type: ActivityType,
        activity_title: str,
        activity_description: Optional[str] = None,
        user_id: Optional[UUID] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.activity_type = activity_type
        self.activity_title = activity_title
        self.activity_description = activity_description
        self.metadata = metadata or {}
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.created_at = created_at or datetime.now(timezone.utc)
    
    @classmethod
    def create_user_activity(
        cls,
        tenant_id: Optional[UUID],
        user_id: UUID,
        activity_type: ActivityType,
        title: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> 'ActivityLog':
        """Factory method for creating user activities"""
        return cls(
            tenant_id=tenant_id,
            user_id=user_id,
            activity_type=activity_type,
            activity_title=title,
            activity_description=description,
            metadata=metadata,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def create_system_activity(
        cls,
        tenant_id: Optional[UUID],
        activity_type: ActivityType,
        title: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> 'ActivityLog':
        """Factory method for creating system activities"""
        return cls(
            tenant_id=tenant_id,
            user_id=None,
            activity_type=activity_type,
            activity_title=title,
            activity_description=description,
            metadata=metadata
        )
    
    def get_icon_info(self) -> Dict[str, str]:
        """Get icon and color information based on activity type"""
        icon_map = {
            ActivityType.USER_REGISTERED: {"icon": "UserPlus", "color": "blue"},
            ActivityType.USER_LOGIN: {"icon": "LogIn", "color": "green"},
            ActivityType.USER_LOGOUT: {"icon": "LogOut", "color": "gray"},
            ActivityType.USER_UPDATED: {"icon": "UserCheck", "color": "blue"},
            ActivityType.USER_DELETED: {"icon": "UserX", "color": "red"},
            ActivityType.USER_ROLE_CHANGED: {"icon": "Shield", "color": "purple"},
            
            ActivityType.CONNECTION_ADDED: {"icon": "Database", "color": "green"},
            ActivityType.CONNECTION_UPDATED: {"icon": "Database", "color": "blue"},
            ActivityType.CONNECTION_DELETED: {"icon": "Database", "color": "red"},
            ActivityType.CONNECTION_TESTED: {"icon": "Database", "color": "orange"},
            
            ActivityType.QUERY_EXECUTED: {"icon": "Activity", "color": "blue"},
            ActivityType.QUERY_MILESTONE: {"icon": "BarChart3", "color": "purple"},
            ActivityType.QUERY_FAILED: {"icon": "AlertCircle", "color": "red"},
            
            ActivityType.TENANT_CREATED: {"icon": "Building2", "color": "green"},
            ActivityType.TENANT_UPDATED: {"icon": "Building2", "color": "blue"},
            ActivityType.TENANT_DELETED: {"icon": "Building2", "color": "red"},
            
            ActivityType.SETTINGS_CHANGED: {"icon": "Settings", "color": "gray"},
            ActivityType.EXPORT_GENERATED: {"icon": "Download", "color": "blue"},
            ActivityType.IMPORT_COMPLETED: {"icon": "Upload", "color": "green"},
            
            ActivityType.SYSTEM_ERROR: {"icon": "AlertTriangle", "color": "red"},
            ActivityType.SYSTEM_MAINTENANCE: {"icon": "Wrench", "color": "orange"},
        }
        return icon_map.get(self.activity_type, {"icon": "Activity", "color": "gray"})
    
    def get_relative_time(self) -> str:
        """Get human-readable relative time"""
        now = datetime.now(timezone.utc)
        diff = now - self.created_at
        
        seconds = diff.total_seconds()
        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif seconds < 604800:
            days = int(seconds / 86400)
            return f"{days} day{'s' if days > 1 else ''} ago"
        else:
            return self.created_at.strftime("%Y-%m-%d")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        icon_info = self.get_icon_info()
        return {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "activity_type": self.activity_type.value,
            "activity_title": self.activity_title,
            "activity_description": self.activity_description,
            "metadata": self.metadata,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "created_at": self.created_at.isoformat(),
            "relative_time": self.get_relative_time(),
            "icon": icon_info["icon"],
            "color": icon_info["color"]
        }