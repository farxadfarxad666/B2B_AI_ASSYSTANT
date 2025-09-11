"""
Settings API Controller
Handles all settings-related HTTP endpoints
"""

from typing import Dict, Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse

from domain.entities.settings import SettingsLevel, SettingsCategory
from services.settings_service import SettingsService
from shared.constants import UserRole
from utils.auth import get_current_user, get_current_admin_user
from infrastructure.database.internal_db import get_internal_db
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.repositories.settings_repository import SettingsRepository
from services.cache_service import CacheService
from services.activity_service import ActivityService
from presentation.schemas.settings_schemas import (
    SettingsResponse,
    SettingsUpdateRequest,
    SettingsCategoryResponse,
    SettingsHistoryResponse,
    SettingsSummaryResponse,
    SettingsExportRequest,
    SettingsImportRequest,
    SettingsCopyRequest
)

router = APIRouter(prefix="/settings", tags=["Settings"])


async def get_settings_service(db: AsyncSession = Depends(get_internal_db)) -> SettingsService:
    """Dependency to get SettingsService."""
    settings_repository = SettingsRepository(db)
    cache_service = CacheService()
    activity_service = ActivityService(db)
    return SettingsService(settings_repository, cache_service, activity_service)


async def require_admin(current_user = Depends(get_current_user)):
    """Require admin role for the current user."""
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


async def require_super_admin(current_user = Depends(get_current_user)):
    """Require super admin role for the current user."""
    if current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin privileges required"
        )
    return current_user


@router.get("/user", response_model=Dict[str, Any])
async def get_user_settings(
    category: Optional[SettingsCategory] = Query(None, description="Specific category to retrieve"),
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get effective settings for the current user (merged from all levels)"""
    try:
        settings = await settings_service.get_user_settings(
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            category=category
        )
        return settings
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve user settings: {str(e)}"
        )


@router.put("/user/{category}", response_model=SettingsResponse)
async def update_user_settings(
    category: SettingsCategory,
    request: SettingsUpdateRequest,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Update user-level settings for a specific category"""
    try:
        result = await settings_service.update_user_settings(
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            category=category,
            updates=request.settings_data,
            updated_by=current_user.id
        )
        return SettingsResponse.from_entity(result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user settings: {str(e)}"
        )


@router.get("/tenant", response_model=Dict[str, Any])
async def get_tenant_settings(
    category: Optional[SettingsCategory] = Query(None, description="Specific category to retrieve"),
    current_user = Depends(require_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get tenant-level settings (admin only)"""
    try:
        # For tenant settings, we need to get the raw tenant settings, not merged
        tenant_id = current_user.tenant_id
        
        if category:
            settings = await settings_service.repository.get_by_category(
                level=SettingsLevel.TENANT,
                entity_id=tenant_id,
                category=category
            )
            return settings.settings_data if settings else {}
        else:
            # Get all categories
            all_settings = {}
            for cat in SettingsCategory:
                cat_settings = await settings_service.repository.get_by_category(
                    level=SettingsLevel.TENANT,
                    entity_id=tenant_id,
                    category=cat
                )
                all_settings[cat.value] = cat_settings.settings_data if cat_settings else {}
            return all_settings
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve tenant settings: {str(e)}"
        )


@router.put("/tenant/{category}", response_model=SettingsResponse)
async def update_tenant_settings(
    category: SettingsCategory,
    request: SettingsUpdateRequest,
    current_user = Depends(require_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Update tenant-level settings (admin only)"""
    try:
        result = await settings_service.update_tenant_settings(
            tenant_id=current_user.tenant_id,
            category=category,
            updates=request.settings_data,
            updated_by=current_user.id,
            user_role=UserRole(current_user.role)
        )
        return SettingsResponse.from_entity(result)
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update tenant settings: {str(e)}"
        )


@router.get("/system", response_model=Dict[str, Any])
async def get_system_settings(
    category: Optional[SettingsCategory] = Query(None, description="Specific category to retrieve"),
    current_user = Depends(require_super_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get system-level settings (super admin only)"""
    try:
        system_id = UUID("00000000-0000-0000-0000-000000000000")
        
        if category:
            settings = await settings_service.repository.get_by_category(
                level=SettingsLevel.SYSTEM,
                entity_id=system_id,
                category=category
            )
            return settings.settings_data if settings else {}
        else:
            # Get all categories
            all_settings = {}
            for cat in SettingsCategory:
                cat_settings = await settings_service.repository.get_by_category(
                    level=SettingsLevel.SYSTEM,
                    entity_id=system_id,
                    category=cat
                )
                all_settings[cat.value] = cat_settings.settings_data if cat_settings else {}
            return all_settings
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve system settings: {str(e)}"
        )


@router.put("/system/{category}", response_model=SettingsResponse)
async def update_system_settings(
    category: SettingsCategory,
    request: SettingsUpdateRequest,
    current_user = Depends(require_super_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Update system-level settings (super admin only)"""
    try:
        result = await settings_service.update_system_settings(
            category=category,
            updates=request.settings_data,
            updated_by=current_user.id,
            user_role=UserRole.SUPER_ADMIN
        )
        return SettingsResponse.from_entity(result)
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update system settings: {str(e)}"
        )


@router.post("/reset/{level}/{category}")
async def reset_settings_to_defaults(
    level: SettingsLevel,
    category: SettingsCategory,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Reset settings to default values"""
    try:
        # Determine entity_id based on level
        if level == SettingsLevel.USER:
            entity_id = current_user.id
        elif level == SettingsLevel.TENANT:
            # Require admin for tenant reset
            if current_user.role not in ["admin", "super_admin"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Admin privileges required to reset tenant settings"
                )
            entity_id = current_user.tenant_id
        else:  # SYSTEM
            # Require super admin for system reset
            if current_user.role != "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Super admin privileges required to reset system settings"
                )
            entity_id = UUID("00000000-0000-0000-0000-000000000000")
        
        result = await settings_service.reset_to_defaults(
            level=level,
            entity_id=entity_id,
            category=category,
            reset_by=current_user.id
        )
        return SettingsResponse.from_entity(result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reset settings: {str(e)}"
        )


@router.get("/history/{settings_id}", response_model=List[SettingsHistoryResponse])
async def get_settings_history(
    settings_id: UUID,
    limit: int = Query(50, ge=1, le=200),
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get change history for specific settings"""
    try:
        history = await settings_service.get_settings_history(settings_id, limit)
        return [SettingsHistoryResponse.from_entity(h) for h in history]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve settings history: {str(e)}"
        )


@router.post("/rollback/{settings_id}/{version}")
async def rollback_settings(
    settings_id: UUID,
    version: int,
    current_user = Depends(require_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Rollback settings to a previous version"""
    try:
        result = await settings_service.rollback_settings(
            settings_id=settings_id,
            version=version,
            rollback_by=current_user.id
        )
        if result:
            return SettingsResponse.from_entity(result)
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Settings version not found"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to rollback settings: {str(e)}"
        )


@router.get("/summary", response_model=SettingsSummaryResponse)
async def get_settings_summary(
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Get a summary of all settings for the current tenant"""
    try:
        summary = await settings_service.get_settings_summary(
            tenant_id=current_user.tenant_id
        )
        return SettingsSummaryResponse(**summary)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve settings summary: {str(e)}"
        )


@router.post("/export")
async def export_settings(
    request: SettingsExportRequest,
    current_user = Depends(require_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Export settings for backup or migration"""
    try:
        # Determine entity_id based on level
        if request.level == SettingsLevel.USER:
            entity_id = current_user.id
        elif request.level == SettingsLevel.TENANT:
            entity_id = current_user.tenant_id
        else:  # SYSTEM
            if current_user.role != "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Super admin privileges required to export system settings"
                )
            entity_id = UUID("00000000-0000-0000-0000-000000000000")
        
        data = await settings_service.export_settings(
            level=request.level,
            entity_id=entity_id,
            format=request.format,
            include_defaults=request.include_defaults
        )
        
        return JSONResponse(
            content={"data": data, "format": request.format},
            media_type="application/json"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export settings: {str(e)}"
        )


@router.post("/import")
async def import_settings(
    request: SettingsImportRequest,
    current_user = Depends(require_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Import settings from backup or migration"""
    try:
        # Determine entity_id based on level
        if request.level == SettingsLevel.USER:
            entity_id = current_user.id
        elif request.level == SettingsLevel.TENANT:
            entity_id = current_user.tenant_id
        else:  # SYSTEM
            if current_user.role != "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Super admin privileges required to import system settings"
                )
            entity_id = UUID("00000000-0000-0000-0000-000000000000")
        
        result = await settings_service.import_settings(
            level=request.level,
            entity_id=entity_id,
            data=request.data,
            format=request.format,
            merge=request.merge,
            imported_by=current_user.id
        )
        
        return {
            "message": "Settings imported successfully",
            "imported_count": len(result)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to import settings: {str(e)}"
        )


@router.post("/copy")
async def copy_settings(
    request: SettingsCopyRequest,
    current_user = Depends(require_admin),
    settings_service: SettingsService = Depends(get_settings_service)
):
    """Copy settings from one entity to another"""
    try:
        result = await settings_service.copy_settings(
            source_entity_id=request.source_entity_id,
            target_entity_id=request.target_entity_id,
            level=request.level,
            categories=request.categories,
            copied_by=current_user.id
        )
        
        return {
            "message": "Settings copied successfully",
            "copied_count": len(result)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to copy settings: {str(e)}"
        )


@router.get("/categories", response_model=List[SettingsCategoryResponse])
async def get_settings_categories(
    current_user: dict = Depends(get_current_user)
):
    """Get all available settings categories with descriptions"""
    categories = []
    
    category_descriptions = {
        SettingsCategory.GENERAL: "General application settings and preferences",
        SettingsCategory.SECURITY: "Security and authentication configurations",
        SettingsCategory.PERFORMANCE: "Performance optimization and resource limits",
        SettingsCategory.AI_MODELS: "AI model configurations and parameters",
        SettingsCategory.QUERY_EXECUTION: "Query execution and optimization settings",
        SettingsCategory.DATA_GOVERNANCE: "Data governance and compliance policies",
        SettingsCategory.CACHING: "Cache configuration and strategies",
        SettingsCategory.INTEGRATIONS: "External service integrations",
        SettingsCategory.NOTIFICATIONS: "Notification preferences and channels",
        SettingsCategory.WEBHOOKS: "Webhook endpoints and configurations",
        SettingsCategory.APPEARANCE: "UI/UX appearance and theming",
        SettingsCategory.DASHBOARDS: "Dashboard configurations and templates",
        SettingsCategory.VISUALIZATIONS: "Visualization preferences and defaults",
        SettingsCategory.MONITORING: "Monitoring and observability settings",
        SettingsCategory.AUDIT: "Audit logging and retention policies",
        SettingsCategory.COMPLIANCE: "Compliance framework configurations",
        SettingsCategory.MACHINE_LEARNING: "Machine learning features and models",
        SettingsCategory.NATURAL_LANGUAGE: "Natural language processing settings",
        SettingsCategory.FEDERATION: "Data federation and distributed queries"
    }
    
    for category in SettingsCategory:
        categories.append(SettingsCategoryResponse(
            name=category.value,
            display_name=category.value.replace("_", " ").title(),
            description=category_descriptions.get(category, ""),
            icon=_get_category_icon(category)
        ))
    
    return categories


def _get_category_icon(category: SettingsCategory) -> str:
    """Get icon name for a settings category"""
    icon_map = {
        SettingsCategory.GENERAL: "cog",
        SettingsCategory.SECURITY: "shield",
        SettingsCategory.PERFORMANCE: "bolt",
        SettingsCategory.AI_MODELS: "brain",
        SettingsCategory.QUERY_EXECUTION: "database",
        SettingsCategory.DATA_GOVERNANCE: "lock",
        SettingsCategory.CACHING: "memory",
        SettingsCategory.INTEGRATIONS: "plug",
        SettingsCategory.NOTIFICATIONS: "bell",
        SettingsCategory.WEBHOOKS: "webhook",
        SettingsCategory.APPEARANCE: "palette",
        SettingsCategory.DASHBOARDS: "chart",
        SettingsCategory.VISUALIZATIONS: "graph",
        SettingsCategory.MONITORING: "activity",
        SettingsCategory.AUDIT: "clipboard",
        SettingsCategory.COMPLIANCE: "check-circle",
        SettingsCategory.MACHINE_LEARNING: "cpu",
        SettingsCategory.NATURAL_LANGUAGE: "message",
        SettingsCategory.FEDERATION: "network"
    }
    return icon_map.get(category, "cog")