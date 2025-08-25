"""
Legacy AuthService - kept for backward compatibility.
New authentication logic is in application/use_cases/auth_use_cases.py
This service is deprecated and should be replaced with use cases.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from shared.constants import UserRole
from services.jwt_service import jwt_service
from infrastructure.repositories.user_repository import UserRepository
from infrastructure.database.internal_db import get_internal_db
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

logger = structlog.get_logger()
security = HTTPBearer()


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


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get current authenticated user from JWT token."""
    try:
        # Decode the JWT token
        payload = jwt_service.decode_access_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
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