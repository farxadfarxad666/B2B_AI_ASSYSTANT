"""
Activity API Routes
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.internal_db import get_internal_db
from services.activity_service import ActivityService
from presentation.api.auth_controller import get_current_user
from domain.value_objects.jwt_payload import JWTPayload
from domain.entities.activity_log import ActivityType
import structlog

logger = structlog.get_logger()

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("/recent", response_model=List[Dict[str, Any]])
async def get_recent_activities(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    activity_type: Optional[str] = None,
    current_user: JWTPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_internal_db)
):
    """
    Get recent activities for the current user's tenant
    
    - **limit**: Number of activities to return (max 100)
    - **offset**: Number of activities to skip
    - **activity_type**: Filter by activity type (optional)
    """
    try:
        service = ActivityService(session)
        
        # Parse activity type if provided
        activity_types = None
        if activity_type:
            try:
                activity_types = [ActivityType(activity_type)]
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid activity type: {activity_type}")
        
        # Get activities based on user role
        if current_user.role == "super_admin":
            # Super admin can see all activities
            activities = await service.get_recent_activities(
                activity_types=activity_types,
                limit=limit,
                offset=offset
            )
        else:
            # Regular users see only their tenant's activities
            activities = await service.get_recent_activities(
                tenant_id=current_user.tenant_id,
                activity_types=activity_types,
                limit=limit,
                offset=offset
            )
        
        return activities
    except Exception as e:
        logger.error("Failed to get recent activities", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve activities")


@router.get("/dashboard", response_model=List[Dict[str, Any]])
async def get_dashboard_activities(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: JWTPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_internal_db)
):
    """
    Get activities formatted for dashboard display
    
    - **limit**: Number of activities to return (max 50)
    """
    try:
        service = ActivityService(session)
        
        # Get activities based on user role
        if current_user.role == "super_admin":
            activities = await service.get_activities_for_dashboard(limit=limit)
        else:
            activities = await service.get_activities_for_dashboard(
                tenant_id=current_user.tenant_id,
                limit=limit
            )
        
        return activities
    except Exception as e:
        logger.error("Failed to get dashboard activities", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve dashboard activities")


@router.get("/stats", response_model=Dict[str, Any])
async def get_activity_stats(
    days: int = Query(default=30, ge=1, le=365),
    current_user: JWTPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_internal_db)
):
    """
    Get activity statistics for the specified period
    
    - **days**: Number of days to include in stats (max 365)
    """
    try:
        service = ActivityService(session)
        
        # Get stats based on user role
        if current_user.role == "super_admin":
            stats = await service.get_activity_stats(days=days)
        else:
            stats = await service.get_activity_stats(
                tenant_id=current_user.tenant_id,
                days=days
            )
        
        return stats
    except Exception as e:
        logger.error("Failed to get activity stats", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve activity statistics")


@router.get("/types", response_model=List[str])
async def get_activity_types(
    current_user: JWTPayload = Depends(get_current_user)
):
    """
    Get list of available activity types
    """
    return [activity_type.value for activity_type in ActivityType]


@router.delete("/cleanup")
async def cleanup_old_activities(
    days: int = Query(default=90, ge=30, le=365),
    current_user: JWTPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_internal_db)
):
    """
    Clean up activities older than specified days (admin only)
    
    - **days**: Activities older than this many days will be deleted (min 30, max 365)
    """
    # Check if user is admin
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(status_code=403, detail="Only admins can cleanup activities")
    
    try:
        service = ActivityService(session)
        
        # Cleanup based on user role
        if current_user.role == "super_admin":
            count = await service.cleanup_old_activities(days=days)
        else:
            count = await service.cleanup_old_activities(
                days=days,
                tenant_id=current_user.tenant_id
            )
        
        return {
            "message": f"Successfully cleaned up {count} old activities",
            "count": count,
            "days": days
        }
    except Exception as e:
        logger.error("Failed to cleanup old activities", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to cleanup activities")


@router.get("/my-activities", response_model=List[Dict[str, Any]])
async def get_my_activities(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: JWTPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_internal_db)
):
    """
    Get activities for the current user only
    
    - **limit**: Number of activities to return (max 100)
    - **offset**: Number of activities to skip
    """
    try:
        service = ActivityService(session)
        
        activities = await service.get_recent_activities(
            user_id=current_user.id,
            limit=limit,
            offset=offset
        )
        
        return activities
    except Exception as e:
        logger.error("Failed to get user activities", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve your activities")