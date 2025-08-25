from enum import Enum


class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"  # Can see and manage all tenants
    ADMIN = "admin"  # Can manage their own tenant
    ANALYST = "analyst"
    VIEWER = "viewer"