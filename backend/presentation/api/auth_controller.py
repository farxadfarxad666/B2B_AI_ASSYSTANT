from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt
from datetime import datetime
from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.user_repository import UserRepository
from infrastructure.repositories.tenant_repository import TenantRepository
from infrastructure.repositories.redis_token_repository import RedisTokenRepository
from services.jwt_service import JWTService
from services.activity_service import ActivityService
from domain.entities.activity_log import ActivityType
from application.use_cases.auth_use_cases import (
    RegisterUserUseCase,
    LoginUseCase,
    RefreshTokenUseCase,
    LogoutUseCase,
    LogoutAllDevicesUseCase,
    ChangePasswordUseCase,
    VerifyTokenUseCase
)
from presentation.schemas.auth_schemas import (
    LoginRequest, LoginResponse, RegisterRequest, RegisterWithOrganizationRequest, UserResponse,
    RefreshTokenRequest, RefreshTokenResponse, ChangePasswordRequest,
    LogoutRequest
)
from shared.constants import UserRole
from shared.exceptions.base import AIAnalystException
from domain.value_objects.jwt_payload import JWTPayload
from typing import Optional
from uuid import UUID
import structlog

logger = structlog.get_logger()
auth_router = APIRouter(prefix="/auth", tags=["authentication"])
security = HTTPBearer()


async def get_jwt_service() -> JWTService:
    """Dependency to get JWT service."""
    redis_token_repo = RedisTokenRepository()
    return JWTService(redis_token_repo)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    jwt_service: JWTService = Depends(get_jwt_service)
) -> JWTPayload:
    """Get current authenticated user from JWT token."""
    token = credentials.credentials
    
    verify_use_case = VerifyTokenUseCase(jwt_service)
    payload = await verify_use_case.execute(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return payload


@auth_router.post("/login", response_model=LoginResponse)
async def login(
    login_request: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_internal_db)
):
    """Authenticate user and return access and refresh tokens."""
    try:
        user_repo = UserRepository(db)
        jwt_service = JWTService(RedisTokenRepository())
        activity_service = ActivityService(db)
        
        login_use_case = LoginUseCase(user_repo, jwt_service)
        result = await login_use_case.execute(login_request.email, login_request.password)
        
        # Log successful login activity
        await activity_service.log_user_login(
            user_id=result["user"]["id"],
            tenant_id=result["user"]["tenant_id"],
            email=result["user"]["email"],
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )
        
        return LoginResponse(
            access_token=result["access_token"],
            refresh_token=result["refresh_token"],
            token_type=result["token_type"],
            user_id=result["user"]["id"],
            tenant_id=result["user"]["tenant_id"],
            email=result["user"]["email"],
            full_name=result["user"]["full_name"],
            role=result["user"]["role"]
        )
        
    except AIAnalystException as e:
        # Log failed login attempt
        activity_service = ActivityService(db)
        await activity_service.log_activity(
            activity_type=ActivityType.SYSTEM_ERROR,
            title="Failed login attempt",
            description=f"Failed login attempt for {login_request.email}",
            tenant_id=None,
            user_id=None,
            metadata={
                "email": login_request.email,
                "error": str(e)
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Login failed", email=login_request.email, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@auth_router.post("/register", response_model=UserResponse)
async def register(
    register_request: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_internal_db)
):
    """Register a new user."""
    try:
        user_repo = UserRepository(db)
        tenant_repo = TenantRepository(db)
        activity_service = ActivityService(db)
        
        register_use_case = RegisterUserUseCase(user_repo, tenant_repo)
        user = await register_use_case.execute(
            tenant_id=register_request.tenant_id,
            email=register_request.email,
            password=register_request.password,
            full_name=register_request.full_name,
            role=UserRole(register_request.role) if register_request.role else UserRole.VIEWER
        )
        
        # Log user registration activity
        await activity_service.log_user_registration(
            user_id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            role=user.role.value,
            ip_address=request.client.host if request.client else None
        )
        
        return UserResponse(
            id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            full_name=user.full_name,
            role=user.role.value,
            is_active=user.is_active
        )
        
    except AIAnalystException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Registration failed", email=register_request.email, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@auth_router.post("/register-with-organization", response_model=LoginResponse)
async def register_with_organization(
    request: RegisterWithOrganizationRequest,
    db: AsyncSession = Depends(get_internal_db)
):
    """Register a new user and create organization in one step."""
    try:
        user_repo = UserRepository(db)
        tenant_repo = TenantRepository(db)
        
        # First, check if organization name already exists
        existing_org = await tenant_repo.get_by_name(request.organization_name)
        if existing_org:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization with this name already exists"
            )
        
        # Check if user already exists
        existing_user = await user_repo.get_by_email(request.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        
        # Create organization first
        from domain.entities.tenant import Tenant
        organization = Tenant.create(
            name=request.organization_name,
            description=request.organization_description
        )
        
        created_org = await tenant_repo.create(organization)
        
        # Set the user as the owner of the organization
        created_org.created_by = created_org.id  # Will be updated after user creation
        
        # Create user with the new organization
        register_use_case = RegisterUserUseCase(user_repo, tenant_repo)
        user = await register_use_case.execute(
            tenant_id=created_org.id,
            email=request.email,
            password=request.password,
            full_name=request.full_name,
            role=UserRole.ADMIN  # First user in org should be admin
        )
        
        # Update organization to show this user as creator
        created_org.created_by = user.id
        await tenant_repo.update(created_org)
        
        # Auto-login the user
        login_use_case = LoginUseCase(user_repo, tenant_repo)
        login_result = await login_use_case.execute(
            email=request.email,
            password=request.password
        )
        
        logger.info("User registered with new organization", 
                   user_id=user.id, 
                   tenant_id=created_org.id,
                   org_name=request.organization_name)
        
        return LoginResponse(
            access_token=login_result.access_token,
            refresh_token=login_result.refresh_token,
            token_type="bearer",
            user_id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            full_name=user.full_name,
            role=user.role.value
        )
        
    except HTTPException:
        raise
    except AIAnalystException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Registration with organization failed", 
                    email=request.email, 
                    org_name=request.organization_name, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@auth_router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    jwt_service: JWTService = Depends(get_jwt_service)
):
    """Refresh access token using refresh token."""
    try:
        
        refresh_use_case = RefreshTokenUseCase(jwt_service)
        result = await refresh_use_case.execute(request.refresh_token)
        
        return RefreshTokenResponse(
            access_token=result["access_token"],
            refresh_token=result["refresh_token"],
            token_type=result["token_type"]
        )
        
    except AIAnalystException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Token refresh failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@auth_router.post("/logout")
async def logout(
    logout_request: LogoutRequest,
    request: Request,
    jwt_service: JWTService = Depends(get_jwt_service),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_internal_db)
):
    """Logout user by revoking tokens."""
    try:
        user_id = None
        tenant_id = None
        user_email = None
        
        # If access token is provided in header, blacklist it too
        if credentials and credentials.credentials:
            try:
                # Decode to get JTI and user info
                payload_dict = jwt.decode(
                    credentials.credentials, 
                    jwt_service.secret_key, 
                    algorithms=[jwt_service.algorithm]
                )
                access_jti = payload_dict.get("jti")
                user_id = payload_dict.get("sub")
                tenant_id = payload_dict.get("tenant_id")
                user_email = payload_dict.get("email")
                
                if access_jti:
                    # Blacklist the access token
                    exp = payload_dict.get("exp", int(datetime.now().timestamp()) + 3600)
                    await jwt_service.redis_token_repository.revoke_token(
                        access_jti, 
                        ttl_seconds=max(exp - int(datetime.now().timestamp()), 1)
                    )
                    logger.info("Access token blacklisted", jti=access_jti)
            except Exception as e:
                logger.warning("Could not blacklist access token", error=str(e))
        
        # Revoke refresh token
        logout_use_case = LogoutUseCase(jwt_service)
        success = await logout_use_case.execute(logout_request.refresh_token)
        
        # Log logout activity if we have user info
        if user_id and success:
            activity_service = ActivityService(db)
            await activity_service.log_activity(
                activity_type=ActivityType.USER_LOGOUT,
                title="User logged out",
                description=f"{user_email if user_email else 'User'} logged out",
                tenant_id=UUID(tenant_id) if tenant_id else None,
                user_id=UUID(user_id) if user_id else None,
                metadata={"email": user_email} if user_email else {},
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent")
            )
        
        return {"message": "Logout successful" if success else "Logout completed"}
        
    except Exception as e:
        logger.error("Logout failed", error=str(e))
        return {"message": "Logout completed"}  # Always return success for logout


@auth_router.post("/logout-all")
async def logout_all_devices(
    current_user: JWTPayload = Depends(get_current_user),
    jwt_service: JWTService = Depends(get_jwt_service)
):
    """Logout user from all devices."""
    try:
        
        logout_all_use_case = LogoutAllDevicesUseCase(jwt_service)
        success = await logout_all_use_case.execute(current_user.user_id)
        
        return {"message": "Logged out from all devices successfully"}
        
    except AIAnalystException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Logout all devices failed", user_id=current_user.user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to logout from all devices"
        )


@auth_router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: JWTPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db),
    jwt_service: JWTService = Depends(get_jwt_service)
):
    """Change user password."""
    try:
        user_repo = UserRepository(db)
        
        change_password_use_case = ChangePasswordUseCase(user_repo, jwt_service)
        success = await change_password_use_case.execute(
            user_id=current_user.user_id,
            current_password=request.current_password,
            new_password=request.new_password,
            logout_all_devices=request.logout_all_devices
        )
        
        return {"message": "Password changed successfully"}
        
    except AIAnalystException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("Password change failed", user_id=current_user.user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed"
        )


@auth_router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: JWTPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get current user information."""
    try:
        user_repo = UserRepository(db)
        user = await user_repo.get_by_id(current_user.user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return UserResponse(
            id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            full_name=user.full_name,
            role=user.role.value,
            is_active=user.is_active
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Get user info failed", user_id=current_user.user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )