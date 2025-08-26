from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Optional
from shared.constants import UserRole
from domain.value_objects.password import Password


class User:
    """User domain entity - represents an application user."""
    
    def __init__(
        self,
        tenant_id: Optional[UUID],  # Made optional for super_admin
        email: str,
        password: Password,
        full_name: Optional[str] = None,
        role: UserRole = UserRole.VIEWER,
        is_active: bool = True,
        id: Optional[UUID] = None,
        last_login: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.tenant_id = tenant_id  # Can be None for super_admin
        self.email = email
        self.password = password
        self.full_name = full_name
        self.role = role
        self.is_active = is_active
        self.last_login = last_login
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)
    
    def deactivate(self):
        """Deactivate user."""
        self.is_active = False
        self.updated_at = datetime.now(timezone.utc)
    
    def change_role(self, new_role: UserRole):
        """Change user role."""
        self.role = new_role
        self.updated_at = datetime.now(timezone.utc)
    
    def record_login(self):
        """Record user login."""
        self.last_login = datetime.now(timezone.utc)
    
    def can_access_tenant(self, tenant_id: UUID) -> bool:
        """Check if user can access specific tenant."""
        # Super admin (with no tenant_id) can access any tenant
        if self.role == UserRole.SUPER_ADMIN and self.tenant_id is None:
            return self.is_active
        # Regular users can only access their own tenant
        return self.tenant_id == tenant_id and self.is_active
    
    def verify_password(self, plain_password: str, secret_word: str) -> bool:
        """Verify password using the Password value object."""
        return self.password.verify(plain_password, secret_word)
    
    def change_password(self, new_password: str, secret_word: str):
        """Change user password."""
        self.password = Password.create_from_plain(new_password, secret_word)
        self.updated_at = datetime.now(timezone.utc)