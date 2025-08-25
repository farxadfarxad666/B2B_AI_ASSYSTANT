"""
Authentication and authorization utilities
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.user_repository import UserRepository
from services.jwt_service import jwt_service
from shared.constants.user_roles import UserRole
import structlog

logger = structlog.get_logger()
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get current authenticated user from JWT token."""
    try:
        # Decode the JWT token
        payload = jwt_service.decode_access_token(credentials.credentials)
        
        # Try both 'sub' and 'user_id' fields for compatibility
        user_id = payload.get("sub") or payload.get("user_id")
        
        if user_id is None:
            logger.error("No user_id in token payload", payload_keys=list(payload.keys()))
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
        
        # Convert to UUID if it's a string
        from uuid import UUID
        if isinstance(user_id, str):
            try:
                user_id = UUID(user_id)
            except ValueError:
                logger.error("Invalid user_id format", user_id=user_id)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid user ID format"
                )
        
        # Get user from database
        user_repo = UserRepository(db)
        user = await user_repo.get_by_id(user_id)
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Inactive user"
            )
        
        return user
        
    except Exception as e:
        logger.error("Authentication failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )


async def get_current_admin_user(
    current_user = Depends(get_current_user)
):
    """Get current user and verify admin permissions."""
    
    # Check if user has admin or super_admin role
    if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    return current_user


async def get_current_super_admin_user(
    current_user = Depends(get_current_user)
):
    """Get current user and verify super admin permissions."""
    
    # Check if user has super_admin role
    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required"
        )
    
    return current_user


def check_user_permissions(user, required_role: UserRole) -> bool:
    """Check if user has required permissions."""
    role_hierarchy = {
        UserRole.VIEWER: 1,
        UserRole.ANALYST: 2,
        UserRole.ADMIN: 3,
        UserRole.SUPER_ADMIN: 4
    }
    
    user_level = role_hierarchy.get(user.role, 0)
    required_level = role_hierarchy.get(required_role, 0)
    
    return user_level >= required_level and user.is_active