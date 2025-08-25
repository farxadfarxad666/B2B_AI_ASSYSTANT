"""
Tenant/Organization Management Controller
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import List

from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.tenant_repository import TenantRepository
from presentation.schemas.tenant_schemas import (
    TenantCreateRequest,
    TenantResponse,
    TenantUpdateRequest
)
from services.auth_service import get_current_user
from presentation.schemas.auth_schemas import UserResponse
from domain.entities.tenant import Tenant
import structlog

logger = structlog.get_logger()
tenant_router = APIRouter()


@tenant_router.post("/admin/create", response_model=TenantResponse)
async def create_tenant_admin(
    request: TenantCreateRequest,
    db: AsyncSession = Depends(get_internal_db)
):
    """
    Create a new organization (admin endpoint - no auth required for now).
    Use this to manually create organizations for companies.
    """
    try:
        logger.info("Creating new organization via admin endpoint", 
                   org_name=request.name)
        
        tenant_repo = TenantRepository(db)
        
        # Check if organization with this name already exists
        existing = await tenant_repo.get_by_name(request.name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization with this name already exists"
            )
        
        # Create organization entity
        organization = Tenant.create(
            name=request.name,
            description=request.description
        )
        
        # Save to database
        created_org = await tenant_repo.create(organization)
        
        logger.info("Organization created successfully", 
                   org_id=created_org.id,
                   org_name=created_org.name)
        
        return TenantResponse(
            id=created_org.id,
            name=created_org.name,
            description=created_org.description,
            is_active=created_org.is_active,
            created_at=created_org.created_at,
            created_by=created_org.created_by or created_org.id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create organization", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create organization"
        )


@tenant_router.post("/", response_model=TenantResponse)
async def create_tenant(
    request: TenantCreateRequest,
    db: AsyncSession = Depends(get_internal_db),
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Create a new tenant/organization.
    """
    try:
        logger.info("Creating new tenant", 
                   tenant_name=request.name,
                   user_id=current_user.id)
        
        tenant_repo = TenantRepository(db)
        
        # Check if tenant with this name already exists
        existing = await tenant_repo.get_by_name(request.name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization with this name already exists"
            )
        
        # Create tenant entity
        tenant = Tenant.create(
            name=request.name,
            description=request.description,
            created_by=current_user.id
        )
        
        # Save to database
        created_tenant = await tenant_repo.create(tenant)
        
        logger.info("Tenant created successfully", 
                   tenant_id=created_tenant.id,
                   tenant_name=created_tenant.name)
        
        return TenantResponse(
            id=created_tenant.id,
            name=created_tenant.name,
            description=created_tenant.description,
            is_active=created_tenant.is_active,
            created_at=created_tenant.created_at,
            created_by=created_tenant.created_by
        )
        
    except Exception as e:
        logger.error("Failed to create tenant", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create organization"
        )


@tenant_router.get("/", response_model=List[TenantResponse])
async def get_user_tenants(
    db: AsyncSession = Depends(get_internal_db),
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Get all tenants/organizations for the current user.
    """
    try:
        logger.info("Fetching user tenants", user_id=current_user.id)
        
        tenant_repo = TenantRepository(db)
        tenants = await tenant_repo.get_by_user(current_user.id)
        
        return [
            TenantResponse(
                id=tenant.id,
                name=tenant.name,
                description=tenant.description,
                is_active=tenant.is_active,
                created_at=tenant.created_at,
                created_by=tenant.created_by
            )
            for tenant in tenants
        ]
        
    except Exception as e:
        logger.error("Failed to fetch user tenants", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch organizations"
        )


@tenant_router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_internal_db),
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Get a specific tenant/organization by ID.
    """
    try:
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found"
            )
        
        # Check if user has access to this tenant
        if tenant.created_by != current_user.id and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this organization"
            )
        
        return TenantResponse(
            id=tenant.id,
            name=tenant.name,
            description=tenant.description,
            is_active=tenant.is_active,
            created_at=tenant.created_at,
            created_by=tenant.created_by
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to fetch tenant", tenant_id=tenant_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch organization"
        )


@tenant_router.put("/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: UUID,
    request: TenantUpdateRequest,
    db: AsyncSession = Depends(get_internal_db),
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Update a tenant/organization.
    """
    try:
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found"
            )
        
        # Check if user has access to modify this tenant
        if tenant.created_by != current_user.id and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to modify this organization"
            )
        
        # Update tenant
        if request.name:
            tenant.name = request.name
        if request.description is not None:
            tenant.description = request.description
        if request.is_active is not None:
            tenant.is_active = request.is_active
        
        updated_tenant = await tenant_repo.update(tenant)
        
        logger.info("Tenant updated successfully", 
                   tenant_id=tenant_id,
                   user_id=current_user.id)
        
        return TenantResponse(
            id=updated_tenant.id,
            name=updated_tenant.name,
            description=updated_tenant.description,
            is_active=updated_tenant.is_active,
            created_at=updated_tenant.created_at,
            created_by=updated_tenant.created_by
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update tenant", tenant_id=tenant_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update organization"
        )


@tenant_router.delete("/{tenant_id}")
async def delete_tenant(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_internal_db),
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Delete a tenant/organization.
    """
    try:
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found"
            )
        
        # Check if user has access to delete this tenant
        if tenant.created_by != current_user.id and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to delete this organization"
            )
        
        await tenant_repo.delete(tenant_id)
        
        logger.info("Tenant deleted successfully", 
                   tenant_id=tenant_id,
                   user_id=current_user.id)
        
        return {"message": "Organization deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete tenant", tenant_id=tenant_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete organization"
        )


@tenant_router.get("/public", response_model=List[dict])
async def get_public_tenants(
    db: AsyncSession = Depends(get_internal_db)
):
    """
    Get public organizations available for registration.
    Returns basic info only (id, name) for privacy.
    """
    try:
        tenant_repo = TenantRepository(db)
        tenants = await tenant_repo.get_active_tenants()
        
        return [
            {
                "id": tenant.id,
                "name": tenant.name,
                "description": tenant.description if len(tenant.description or "") < 100 else None
            }
            for tenant in tenants[:50]  # Limit to 50 for performance
        ]
        
    except Exception as e:
        logger.error("Failed to fetch public tenants", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch organizations"
        )