from pydantic import BaseModel, EmailStr
from typing import Optional, List, Generic, TypeVar, Any, Dict
from uuid import UUID
from datetime import datetime
from enum import Enum

# Generic type for paginated responses
T = TypeVar('T')


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    items: List[T]
    total: int
    skip: int
    limit: int
    
    @property
    def has_next(self) -> bool:
        return (self.skip + self.limit) < self.total
    
    @property
    def has_prev(self) -> bool:
        return self.skip > 0


class AdminStatsResponse(BaseModel):
    """Admin dashboard statistics."""
    total_users: int
    active_users: int
    total_tenants: int
    active_tenants: int
    total_connections: int
    active_connections: int
    total_queries: int


# User schemas
class AdminUserBase(BaseModel):
    """Base user schema for admin."""
    email: EmailStr
    full_name: Optional[str] = None
    role: str = "user"
    is_active: bool = True


class AdminUserCreate(AdminUserBase):
    """Schema for creating user via admin."""
    tenant_id: UUID
    password: str


class AdminUserUpdate(BaseModel):
    """Schema for updating user via admin."""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    tenant_id: Optional[UUID] = None
    password: Optional[str] = None


class AdminTenantInfo(BaseModel):
    """Tenant info for admin responses."""
    id: UUID
    name: str
    is_active: bool
    
    class Config:
        from_attributes = True


class AdminUserResponse(AdminUserBase):
    """User response schema for admin."""
    id: UUID
    tenant_id: Optional[UUID] = None  # Optional for super_admin
    tenant: Optional[AdminTenantInfo] = None
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Tenant schemas
class AdminTenantBase(BaseModel):
    """Base tenant schema for admin."""
    name: str
    description: Optional[str] = None
    plan: str = "basic"
    settings: Optional[str] = None
    is_active: bool = True


class AdminTenantCreate(AdminTenantBase):
    """Schema for creating tenant via admin."""
    pass


class AdminTenantUpdate(BaseModel):
    """Schema for updating tenant via admin."""
    name: Optional[str] = None
    description: Optional[str] = None
    plan: Optional[str] = None
    settings: Optional[str] = None
    is_active: Optional[bool] = None


class AdminTenantResponse(AdminTenantBase):
    """Tenant response schema for admin."""
    id: UUID
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Connection schemas
class AdminConnectionResponse(BaseModel):
    """Connection response schema for admin."""
    id: UUID
    tenant_id: UUID
    tenant: Optional[AdminTenantInfo] = None
    name: str
    connection_type: str
    database_type: str
    host: str
    port: int
    database_name: str
    username: str
    schema_name: Optional[str] = None
    ssl_mode: str
    is_active: bool
    last_scan_at: Optional[datetime] = None
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Query schemas
class AdminUserInfo(BaseModel):
    """User info for admin responses."""
    id: UUID
    email: str
    full_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class AdminQueryResponse(BaseModel):
    """Query response schema for admin."""
    id: UUID
    tenant_id: UUID
    user_id: UUID
    tenant: Optional[AdminTenantInfo] = None
    user: Optional[AdminUserInfo] = None
    connection_id: Optional[UUID] = None
    question: str  # Maps to QueryModel.question
    query_text: Optional[str] = None  # Maps to QueryModel.query_text (can be None)
    generated_sql: Optional[str] = None  # Maps to QueryModel.generated_sql
    status: str
    execution_time_ms: Optional[float] = None  # Maps to QueryModel.execution_time_ms
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Admin action schemas
class AdminActionType(str, Enum):
    """Types of admin actions."""
    CREATE_USER = "create_user"
    UPDATE_USER = "update_user"
    DELETE_USER = "delete_user"
    CREATE_TENANT = "create_tenant"
    UPDATE_TENANT = "update_tenant"
    DELETE_TENANT = "delete_tenant"
    VIEW_QUERIES = "view_queries"
    VIEW_CONNECTIONS = "view_connections"


class AdminActionLog(BaseModel):
    """Admin action log entry."""
    id: UUID
    admin_user_id: UUID
    action_type: AdminActionType
    target_type: str  # user, tenant, connection, etc.
    target_id: Optional[UUID] = None
    details: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Bulk operation schemas
class BulkUserOperation(BaseModel):
    """Bulk operation on users."""
    user_ids: List[UUID]
    action: str  # activate, deactivate, delete
    
    
class BulkOperationResult(BaseModel):
    """Result of bulk operation."""
    success_count: int
    failed_count: int
    failed_items: List[Dict[str, Any]] = []
    message: str