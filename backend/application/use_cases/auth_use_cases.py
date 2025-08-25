from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID

from domain.entities.user import User
from domain.entities.refresh_token import RefreshToken
from domain.value_objects.password import Password
from domain.value_objects.jwt_payload import JWTPayload
from infrastructure.repositories.user_repository import UserRepository
from infrastructure.repositories.tenant_repository import TenantRepository
from infrastructure.repositories.refresh_token_repository import RefreshTokenRepository
from services.jwt_service import JWTService
from shared.constants import UserRole
from shared.exceptions.base import AIAnalystException
from config import settings
import structlog

logger = structlog.get_logger()


class RegisterUserUseCase:
    """Use case for user registration."""
    
    def __init__(
        self,
        user_repository: UserRepository,
        tenant_repository: TenantRepository
    ):
        self.user_repository = user_repository
        self.tenant_repository = tenant_repository
    
    async def execute(
        self,
        tenant_id: UUID,
        email: str,
        password: str,
        full_name: str,
        role: UserRole = UserRole.VIEWER
    ) -> User:
        """Register a new user."""
        try:
            # Check if user already exists
            existing_user = await self.user_repository.find_by_email(email)
            if existing_user:
                raise AIAnalystException("User with this email already exists")
            
            # Verify tenant exists
            tenant_data = await self.tenant_repository.get_by_id(tenant_id)
            if not tenant_data:
                raise AIAnalystException("Tenant not found")
            
            # Create password with SHA-512 and secret word
            password_obj = Password.create_from_plain(password, settings.secret_key)
            
            # Create and save user
            user = await self.user_repository.create(
                tenant_id=tenant_id,
                email=email,
                password=password_obj,
                full_name=full_name,
                role=role
            )
            
            logger.info("User registered successfully", user_id=user.id, email=email)
            return user
            
        except AIAnalystException:
            raise
        except Exception as e:
            logger.error("User registration failed", email=email, error=str(e))
            raise AIAnalystException("Registration failed")


class LoginUseCase:
    """Use case for user login."""
    
    def __init__(
        self,
        user_repository: UserRepository,
        jwt_service: JWTService
    ):
        self.user_repository = user_repository
        self.jwt_service = jwt_service
    
    async def execute(self, email: str, password: str) -> Dict[str, Any]:
        """Authenticate user and return tokens."""
        try:
            # Find user by email
            user = await self.user_repository.find_by_email(email)
            if not user:
                logger.error("User not found", email=email)
                raise AIAnalystException("Invalid email or password")
            
            logger.info("User found, verifying password", 
                       email=email, 
                       has_password=bool(user.password),
                       secret_key=settings.secret_key[:20] + "...")
            
            # Verify password
            if not user.verify_password(password, settings.secret_key):
                logger.error("Password verification failed", email=email)
                raise AIAnalystException("Invalid email or password")
            
            # Check if user is active
            if not user.is_active:
                raise AIAnalystException("Account is deactivated")
            
            # Record login
            user.record_login()
            await self.user_repository.update(user)
            
            # Create JWT payload
            jwt_payload = JWTPayload(
                user_id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                role=user.role.value
            )
            
            # Create tokens
            access_token = self.jwt_service.create_access_token(jwt_payload)
            refresh_token = await self.jwt_service.create_refresh_token(jwt_payload)
            
            logger.info("User logged in successfully", user_id=user.id, email=email)
            
            return {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "role": user.role.value,
                    "tenant_id": user.tenant_id
                }
            }
            
        except AIAnalystException:
            raise
        except Exception as e:
            logger.error("Login failed", email=email, error=str(e))
            raise AIAnalystException("Login failed")


class RefreshTokenUseCase:
    """Use case for refreshing access tokens."""
    
    def __init__(self, jwt_service: JWTService):
        self.jwt_service = jwt_service
    
    async def execute(self, refresh_token: str) -> Dict[str, str]:
        """Refresh access token using refresh token."""
        try:
            result = await self.jwt_service.refresh_access_token(refresh_token)
            if not result:
                raise AIAnalystException("Invalid or expired refresh token")
            
            new_access_token, new_refresh_token = result
            
            logger.info("Tokens refreshed successfully")
            
            return {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer"
            }
            
        except AIAnalystException:
            raise
        except Exception as e:
            logger.error("Token refresh failed", error=str(e))
            raise AIAnalystException("Token refresh failed")


class LogoutUseCase:
    """Use case for user logout."""
    
    def __init__(self, jwt_service: JWTService):
        self.jwt_service = jwt_service
    
    async def execute(self, refresh_token: str) -> bool:
        """Logout user by revoking refresh token."""
        try:
            # Verify and extract JTI from refresh token
            payload = await self.jwt_service.verify_refresh_token(refresh_token)
            if not payload:
                # Token is already invalid, consider logout successful
                return True
            
            # Revoke the refresh token
            success = await self.jwt_service.revoke_refresh_token(payload.jti)
            
            logger.info("User logged out successfully", user_id=payload.user_id)
            return success
            
        except Exception as e:
            logger.error("Logout failed", error=str(e))
            # Even if revocation fails, we consider logout successful
            # since the client will discard the tokens
            return True


class LogoutAllDevicesUseCase:
    """Use case for logging out from all devices."""
    
    def __init__(self, jwt_service: JWTService):
        self.jwt_service = jwt_service
    
    async def execute(self, user_id: UUID) -> bool:
        """Logout user from all devices by revoking all refresh tokens."""
        try:
            success = await self.jwt_service.revoke_all_user_tokens(user_id)
            
            logger.info("User logged out from all devices", user_id=user_id)
            return success
            
        except Exception as e:
            logger.error("Logout all devices failed", user_id=user_id, error=str(e))
            raise AIAnalystException("Failed to logout from all devices")


class ChangePasswordUseCase:
    """Use case for changing user password."""
    
    def __init__(
        self,
        user_repository: UserRepository,
        jwt_service: JWTService
    ):
        self.user_repository = user_repository
        self.jwt_service = jwt_service
    
    async def execute(
        self,
        user_id: UUID,
        current_password: str,
        new_password: str,
        logout_all_devices: bool = True
    ) -> bool:
        """Change user password."""
        try:
            # Get user
            user = await self.user_repository.get_by_id(user_id)
            if not user:
                raise AIAnalystException("User not found")
            
            # Verify current password
            if not user.verify_password(current_password, settings.secret_key):
                raise AIAnalystException("Current password is incorrect")
            
            # Change password
            user.change_password(new_password, settings.secret_key)
            await self.user_repository.update(user)
            
            # Optionally logout from all devices for security
            if logout_all_devices:
                await self.jwt_service.revoke_all_user_tokens(user_id)
            
            logger.info("Password changed successfully", user_id=user_id)
            return True
            
        except AIAnalystException:
            raise
        except Exception as e:
            logger.error("Password change failed", user_id=user_id, error=str(e))
            raise AIAnalystException("Password change failed")


class VerifyTokenUseCase:
    """Use case for verifying access tokens."""
    
    def __init__(self, jwt_service: JWTService):
        self.jwt_service = jwt_service
    
    async def execute(self, access_token: str) -> Optional[JWTPayload]:
        """Verify access token and return payload."""
        try:
            payload = await self.jwt_service.verify_access_token(access_token)
            return payload
            
        except Exception as e:
            logger.warning("Token verification failed", error=str(e))
            return None