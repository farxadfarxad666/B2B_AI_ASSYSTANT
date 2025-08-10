"""
Legacy AuthService - kept for backward compatibility.
New authentication logic is in application/use_cases/auth_use_cases.py
This service is deprecated and should be replaced with use cases.
"""
from typing import Optional
from shared.constants import UserRole
import structlog

logger = structlog.get_logger()


class AuthService:
    """Legacy authentication service - deprecated, use auth use cases instead."""
    
    def __init__(self, user_repository, tenant_repository):
        self.user_repository = user_repository
        self.tenant_repository = tenant_repository
        logger.warning("AuthService is deprecated, use auth use cases instead")
    
    async def check_permissions(self, user, required_role: UserRole) -> bool:
        """Check if user has required permissions."""
        role_hierarchy = {
            UserRole.VIEWER: 1,
            UserRole.ANALYST: 2,
            UserRole.ADMIN: 3
        }
        
        user_level = role_hierarchy.get(user.role, 0)
        required_level = role_hierarchy.get(required_role, 0)
        
        return user_level >= required_level and user.is_active