from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete, update
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict, Any
from uuid import UUID
import structlog

from infrastructure.database.internal_db import get_internal_db
from infrastructure.database.models.user_model import UserModel
from infrastructure.database.models.tenant_model import TenantModel
from infrastructure.database.models.connection_model import ConnectionModel
from infrastructure.database.models.query_model import QueryModel
from infrastructure.database.models.refresh_token_model import RefreshTokenModel
from presentation.schemas.admin_schemas import (
    AdminUserResponse, AdminTenantResponse, AdminConnectionResponse, 
    AdminQueryResponse, AdminStatsResponse, AdminUserCreate, AdminUserUpdate,
    AdminTenantCreate, AdminTenantUpdate, PaginatedResponse
)
from utils.auth import get_current_admin_user
from shared.constants.user_roles import UserRole

logger = structlog.get_logger()
router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get("/stats", response_model=AdminStatsResponse)
async def get_admin_stats(
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get admin dashboard statistics."""
    
    # Check if user is super_admin
    is_super_admin = current_user.role == UserRole.SUPER_ADMIN.value
    
    # Get total counts based on user role
    if is_super_admin:
        # Super admin sees all stats
        total_users = await db.scalar(select(func.count(UserModel.id)))
        active_users = await db.scalar(
            select(func.count(UserModel.id)).where(UserModel.is_active == True)
        )
        total_tenants = await db.scalar(select(func.count(TenantModel.id)))
        active_tenants = await db.scalar(
            select(func.count(TenantModel.id)).where(TenantModel.is_active == True)
        )
        total_connections = await db.scalar(select(func.count(ConnectionModel.id)))
        active_connections = await db.scalar(
            select(func.count(ConnectionModel.id)).where(ConnectionModel.is_active == True)
        )
        total_queries = await db.scalar(select(func.count(QueryModel.id)))
    else:
        # Regular admin sees only their tenant's stats
        total_users = await db.scalar(
            select(func.count(UserModel.id)).where(UserModel.tenant_id == current_user.tenant_id)
        )
        active_users = await db.scalar(
            select(func.count(UserModel.id)).where(
                UserModel.tenant_id == current_user.tenant_id,
                UserModel.is_active == True
            )
        )
        # Regular admin sees only their own tenant
        total_tenants = 1
        # Check if tenant is active by querying the database
        if current_user.tenant_id:
            tenant = await db.get(TenantModel, current_user.tenant_id)
            active_tenants = 1 if tenant and tenant.is_active else 0
        else:
            active_tenants = 0
        
        total_connections = await db.scalar(
            select(func.count(ConnectionModel.id)).where(ConnectionModel.tenant_id == current_user.tenant_id)
        )
        active_connections = await db.scalar(
            select(func.count(ConnectionModel.id)).where(
                ConnectionModel.tenant_id == current_user.tenant_id,
                ConnectionModel.is_active == True
            )
        )
        total_queries = await db.scalar(
            select(func.count(QueryModel.id)).where(QueryModel.tenant_id == current_user.tenant_id)
        )
    
    return AdminStatsResponse(
        total_users=total_users or 0,
        active_users=active_users or 0,
        total_tenants=total_tenants or 0,
        active_tenants=active_tenants or 0,
        total_connections=total_connections or 0,
        active_connections=active_connections or 0,
        total_queries=total_queries or 0
    )


# User Management
@router.get("/users", response_model=PaginatedResponse[AdminUserResponse])
async def get_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    tenant_id: Optional[UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get paginated list of users with filtering."""
    
    query = select(UserModel).options(selectinload(UserModel.tenant))
    
    # Apply filters
    if search:
        search_filter = f"%{search}%"
        query = query.where(
            UserModel.email.ilike(search_filter) |
            UserModel.full_name.ilike(search_filter)
        )
    
    # If not super_admin, restrict to own tenant
    from shared.constants import UserRole
    if current_user.role != UserRole.SUPER_ADMIN.value:
        query = query.where(UserModel.tenant_id == current_user.tenant_id)
    elif tenant_id:
        # Super admin can filter by tenant if specified
        query = query.where(UserModel.tenant_id == tenant_id)
    
    if is_active is not None:
        query = query.where(UserModel.is_active == is_active)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Apply pagination
    query = query.offset(skip).limit(limit).order_by(UserModel.created_at.desc())
    result = await db.execute(query)
    users = result.scalars().all()
    
    return PaginatedResponse(
        items=[AdminUserResponse.from_orm(user) for user in users],
        total=total or 0,
        skip=skip,
        limit=limit
    )


@router.get("/users/{user_id}", response_model=AdminUserResponse)
async def get_user(
    user_id: UUID,
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get user by ID."""
    
    query = select(UserModel).options(selectinload(UserModel.tenant)).where(UserModel.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return AdminUserResponse.from_orm(user)


@router.post("/users", response_model=AdminUserResponse)
async def create_user(
    user_data: AdminUserCreate,
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Create new user."""
    
    # Check if user already exists
    existing_user = await db.scalar(
        select(UserModel).where(UserModel.email == user_data.email)
    )
    if existing_user:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    
    # Verify tenant exists
    tenant = await db.scalar(select(TenantModel).where(TenantModel.id == user_data.tenant_id))
    if not tenant:
        raise HTTPException(status_code=400, detail="Tenant not found")
    
    # Create user
    from domain.value_objects.password import Password
    password_obj = Password.create_from_plain(user_data.password, "default_secret")
    
    new_user = UserModel(
        tenant_id=user_data.tenant_id,
        email=user_data.email,
        hashed_password=password_obj.hashed_password,
        full_name=user_data.full_name,
        role=user_data.role,
        is_active=user_data.is_active
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    logger.info("User created by admin", user_id=str(new_user.id), admin_id=str(current_user.id))
    
    # Load with tenant relationship
    query = select(UserModel).options(selectinload(UserModel.tenant)).where(UserModel.id == new_user.id)
    result = await db.execute(query)
    user = result.scalar_one()
    
    return AdminUserResponse.from_orm(user)


@router.put("/users/{user_id}", response_model=AdminUserResponse)
async def update_user(
    user_id: UUID,
    user_data: AdminUserUpdate,
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Update user."""
    
    user = await db.scalar(select(UserModel).where(UserModel.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update fields
    update_data = user_data.dict(exclude_unset=True)
    if "password" in update_data:
        from domain.value_objects.password import Password
        password_obj = Password.create_from_plain(update_data["password"], "default_secret")
        update_data["hashed_password"] = password_obj.hashed_password
        del update_data["password"]
    
    for field, value in update_data.items():
        setattr(user, field, value)
    
    await db.commit()
    await db.refresh(user)
    
    logger.info("User updated by admin", user_id=str(user_id), admin_id=str(current_user.id))
    
    # Load with tenant relationship
    query = select(UserModel).options(selectinload(UserModel.tenant)).where(UserModel.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one()
    
    return AdminUserResponse.from_orm(user)


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: UUID,
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Delete user."""
    
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    user = await db.scalar(select(UserModel).where(UserModel.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db.execute(delete(UserModel).where(UserModel.id == user_id))
    await db.commit()
    
    logger.info("User deleted by admin", user_id=str(user_id), admin_id=str(current_user.id))
    
    return {"message": "User deleted successfully"}


# Tenant Management
@router.get("/tenants", response_model=PaginatedResponse[AdminTenantResponse])
async def get_tenants(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get paginated list of tenants."""
    
    from shared.constants import UserRole
    query = select(TenantModel)
    
    # If not super_admin, only show their own tenant
    if current_user.role != UserRole.SUPER_ADMIN.value:
        query = query.where(TenantModel.id == current_user.tenant_id)
    
    # Apply filters
    if search:
        search_filter = f"%{search}%"
        query = query.where(TenantModel.name.ilike(search_filter))
    
    if is_active is not None:
        query = query.where(TenantModel.is_active == is_active)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Apply pagination
    query = query.offset(skip).limit(limit).order_by(TenantModel.created_at.desc())
    result = await db.execute(query)
    tenants = result.scalars().all()
    
    return PaginatedResponse(
        items=[AdminTenantResponse.from_orm(tenant) for tenant in tenants],
        total=total or 0,
        skip=skip,
        limit=limit
    )


@router.post("/tenants", response_model=AdminTenantResponse)
async def create_tenant(
    tenant_data: AdminTenantCreate,
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Create new tenant - only super_admin can create tenants."""
    
    from shared.constants import UserRole
    from fastapi import HTTPException
    
    # Only super_admin can create tenants
    if current_user.role != UserRole.SUPER_ADMIN.value:
        raise HTTPException(status_code=403, detail="Only super admin can create organizations")
    
    new_tenant = TenantModel(
        name=tenant_data.name,
        description=tenant_data.description,
        plan=tenant_data.plan,
        settings=tenant_data.settings,
        is_active=tenant_data.is_active,
        created_by=current_user.id
    )
    
    db.add(new_tenant)
    await db.commit()
    await db.refresh(new_tenant)
    
    logger.info("Tenant created by admin", tenant_id=str(new_tenant.id), admin_id=str(current_user.id))
    
    return AdminTenantResponse.from_orm(new_tenant)


# Connection Management
@router.get("/connections", response_model=PaginatedResponse[AdminConnectionResponse])
async def get_connections(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    tenant_id: Optional[UUID] = Query(None),
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get paginated list of connections."""
    
    from shared.constants import UserRole
    query = select(ConnectionModel).options(selectinload(ConnectionModel.tenant))
    
    # If not super_admin, restrict to own tenant
    if current_user.role != UserRole.SUPER_ADMIN.value:
        query = query.where(ConnectionModel.tenant_id == current_user.tenant_id)
    elif tenant_id:
        # Super admin can filter by tenant if specified
        query = query.where(ConnectionModel.tenant_id == tenant_id)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Apply pagination
    query = query.offset(skip).limit(limit).order_by(ConnectionModel.created_at.desc())
    result = await db.execute(query)
    connections = result.scalars().all()
    
    return PaginatedResponse(
        items=[AdminConnectionResponse.from_orm(conn) for conn in connections],
        total=total or 0,
        skip=skip,
        limit=limit
    )


# Query History
@router.get("/queries", response_model=PaginatedResponse[AdminQueryResponse])
async def get_queries(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    tenant_id: Optional[UUID] = Query(None),
    user_id: Optional[UUID] = Query(None),
    current_user: UserModel = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get paginated list of queries."""
    
    from shared.constants import UserRole
    query = select(QueryModel).options(
        selectinload(QueryModel.user),
        selectinload(QueryModel.tenant)
    )
    
    # If not super_admin, restrict to own tenant
    if current_user.role != UserRole.SUPER_ADMIN.value:
        query = query.where(QueryModel.tenant_id == current_user.tenant_id)
    
    if tenant_id:
        query = query.where(QueryModel.tenant_id == tenant_id)
    
    if user_id:
        query = query.where(QueryModel.user_id == user_id)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Apply pagination
    query = query.offset(skip).limit(limit).order_by(QueryModel.created_at.desc())
    result = await db.execute(query)
    queries = result.scalars().all()
    
    return PaginatedResponse(
        items=[AdminQueryResponse.from_orm(q) for q in queries],
        total=total or 0,
        skip=skip,
        limit=limit
    )