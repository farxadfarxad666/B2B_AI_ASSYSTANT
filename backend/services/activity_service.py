"""
Activity Service - Business logic for activity logging and retrieval
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime, timedelta, timezone
from domain.entities.activity_log import ActivityLog, ActivityType
from domain.repositories.activity_log_repository import ActivityLogRepository
from infrastructure.repositories.activity_log_repository_impl import ActivityLogRepositoryImpl
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

logger = structlog.get_logger()


class ActivityService:
    """Service for managing activity logs"""
    
    def __init__(self, session: AsyncSession):
        self.repository: ActivityLogRepository = ActivityLogRepositoryImpl(session)
        self.session = session
    
    async def log_activity(
        self,
        activity_type: ActivityType,
        title: str,
        description: Optional[str] = None,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> ActivityLog:
        """Log a new activity"""
        try:
            if user_id:
                activity = await self.repository.log_user_activity(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    activity_type=activity_type,
                    title=title,
                    description=description,
                    metadata=metadata,
                    ip_address=ip_address,
                    user_agent=user_agent
                )
            else:
                activity = await self.repository.log_system_activity(
                    tenant_id=tenant_id,
                    activity_type=activity_type,
                    title=title,
                    description=description,
                    metadata=metadata
                )
            
            logger.info(
                "Activity logged",
                activity_type=activity_type.value,
                tenant_id=str(tenant_id) if tenant_id else None,
                user_id=str(user_id) if user_id else None
            )
            
            return activity
        except Exception as e:
            logger.error(
                "Failed to log activity",
                activity_type=activity_type.value,
                error=str(e)
            )
            raise
    
    async def get_recent_activities(
        self,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        activity_types: Optional[List[ActivityType]] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get recent activities"""
        try:
            activities = await self.repository.get_recent_activities(
                tenant_id=tenant_id,
                user_id=user_id,
                activity_types=activity_types,
                limit=limit,
                offset=offset
            )
            
            # Convert to dict format with additional info
            return [activity.to_dict() for activity in activities]
        except Exception as e:
            logger.error("Failed to get recent activities", error=str(e))
            raise
    
    async def get_activities_for_dashboard(
        self,
        tenant_id: Optional[UUID] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get activities formatted for dashboard display"""
        try:
            # Get recent activities
            activities = await self.repository.get_recent_activities(
                tenant_id=tenant_id,
                limit=limit
            )
            
            # Format for dashboard
            dashboard_activities = []
            for activity in activities:
                activity_dict = activity.to_dict()
                
                # Add user information if available
                if activity.user_id:
                    from infrastructure.database.models.user_model import UserModel
                    from sqlalchemy import select
                    
                    stmt = select(UserModel).where(UserModel.id == activity.user_id)
                    result = await self.session.execute(stmt)
                    user = result.scalar_one_or_none()
                    
                    if user:
                        activity_dict['user_name'] = user.full_name or user.email
                        activity_dict['user_email'] = user.email
                
                dashboard_activities.append(activity_dict)
            
            return dashboard_activities
        except Exception as e:
            logger.error("Failed to get dashboard activities", error=str(e))
            raise
    
    async def get_activity_stats(
        self,
        tenant_id: Optional[UUID] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get activity statistics for the last N days"""
        try:
            start_date = datetime.now(timezone.utc) - timedelta(days=days)
            end_date = datetime.now(timezone.utc)
            
            stats = await self.repository.get_activity_stats(
                tenant_id=tenant_id,
                start_date=start_date,
                end_date=end_date
            )
            
            # Add additional calculated stats
            stats['period_days'] = days
            stats['daily_average'] = round(stats['total_activities'] / days, 2) if days > 0 else 0
            
            return stats
        except Exception as e:
            logger.error("Failed to get activity stats", error=str(e))
            raise
    
    async def cleanup_old_activities(
        self,
        days: int = 90,
        tenant_id: Optional[UUID] = None
    ) -> int:
        """Clean up activities older than specified days"""
        try:
            older_than = datetime.now(timezone.utc) - timedelta(days=days)
            count = await self.repository.delete_old_activities(
                older_than=older_than,
                tenant_id=tenant_id
            )
            
            logger.info(
                "Cleaned up old activities",
                count=count,
                days=days,
                tenant_id=str(tenant_id) if tenant_id else None
            )
            
            return count
        except Exception as e:
            logger.error("Failed to cleanup old activities", error=str(e))
            raise
    
    # Specific activity logging methods
    
    async def log_user_login(
        self,
        user_id: UUID,
        tenant_id: Optional[UUID],
        email: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> ActivityLog:
        """Log user login activity"""
        return await self.log_activity(
            activity_type=ActivityType.USER_LOGIN,
            title="User logged in",
            description=f"{email} logged into the system",
            tenant_id=tenant_id,
            user_id=user_id,
            metadata={"email": email},
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    async def log_user_registration(
        self,
        user_id: UUID,
        tenant_id: Optional[UUID],
        email: str,
        role: str,
        ip_address: Optional[str] = None
    ) -> ActivityLog:
        """Log user registration activity"""
        return await self.log_activity(
            activity_type=ActivityType.USER_REGISTERED,
            title="New user registered",
            description=f"{email} joined the platform",
            tenant_id=tenant_id,
            user_id=user_id,
            metadata={"email": email, "role": role},
            ip_address=ip_address
        )
    
    async def log_connection_added(
        self,
        tenant_id: UUID,
        connection_id: UUID,
        connection_name: str,
        database_type: str,
        user_id: Optional[UUID] = None
    ) -> ActivityLog:
        """Log database connection added activity"""
        return await self.log_activity(
            activity_type=ActivityType.CONNECTION_ADDED,
            title="Database connection added",
            description=f"{database_type} connection '{connection_name}' established",
            tenant_id=tenant_id,
            user_id=user_id,
            metadata={
                "connection_id": str(connection_id),
                "connection_name": connection_name,
                "database_type": database_type
            }
        )
    
    async def log_query_executed(
        self,
        tenant_id: UUID,
        user_id: UUID,
        query_id: UUID,
        connection_name: str,
        execution_time: float
    ) -> ActivityLog:
        """Log query execution activity"""
        return await self.log_activity(
            activity_type=ActivityType.QUERY_EXECUTED,
            title="Query executed",
            description=f"Query executed on {connection_name}",
            tenant_id=tenant_id,
            user_id=user_id,
            metadata={
                "query_id": str(query_id),
                "connection_name": connection_name,
                "execution_time": execution_time
            }
        )
    
    async def check_and_log_query_milestone(
        self,
        tenant_id: UUID,
        user_id: Optional[UUID] = None
    ) -> Optional[ActivityLog]:
        """Check if a query milestone has been reached and log it"""
        try:
            # Get total query count for the tenant
            from infrastructure.database.models.query_model import QueryModel
            from sqlalchemy import select, func
            
            stmt = select(func.count(QueryModel.id)).where(QueryModel.tenant_id == tenant_id)
            result = await self.session.execute(stmt)
            query_count = result.scalar() or 0
            
            # Check for milestones
            milestones = [100, 500, 1000, 5000, 10000, 50000, 100000]
            
            if query_count in milestones:
                return await self.log_activity(
                    activity_type=ActivityType.QUERY_MILESTONE,
                    title="Query milestone reached",
                    description=f"{query_count:,} queries processed",
                    tenant_id=tenant_id,
                    user_id=user_id,
                    metadata={"milestone": query_count}
                )
            
            return None
        except Exception as e:
            logger.error("Failed to check query milestone", error=str(e))
            return None