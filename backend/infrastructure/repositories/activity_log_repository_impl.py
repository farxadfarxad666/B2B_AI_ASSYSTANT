from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from domain.entities.activity_log import ActivityLog, ActivityType
from domain.repositories.activity_log_repository import ActivityLogRepository
from infrastructure.database.models.activity_log_model import ActivityLogModel
import structlog

logger = structlog.get_logger()


class ActivityLogRepositoryImpl(ActivityLogRepository):
    """SQLAlchemy implementation of ActivityLogRepository"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, activity_log: ActivityLog) -> ActivityLog:
        """Create a new activity log entry"""
        try:
            db_activity = ActivityLogModel.from_entity(activity_log)
            self.session.add(db_activity)
            await self.session.commit()
            await self.session.refresh(db_activity)
            
            logger.info(
                "Activity logged",
                activity_id=str(db_activity.id),
                activity_type=activity_log.activity_type.value,
                tenant_id=str(activity_log.tenant_id) if activity_log.tenant_id else None
            )
            
            return db_activity.to_entity()
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to create activity log", error=str(e))
            raise
    
    async def get_by_id(self, activity_id: UUID) -> Optional[ActivityLog]:
        """Get activity log by ID"""
        result = await self.session.execute(
            select(ActivityLogModel).where(ActivityLogModel.id == activity_id)
        )
        db_activity = result.scalar_one_or_none()
        return db_activity.to_entity() if db_activity else None
    
    async def get_recent_activities(
        self,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        activity_types: Optional[List[ActivityType]] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[ActivityLog]:
        """Get recent activities with optional filters"""
        query = select(ActivityLogModel)
        
        conditions = []
        if tenant_id:
            conditions.append(ActivityLogModel.tenant_id == tenant_id)
        if user_id:
            conditions.append(ActivityLogModel.user_id == user_id)
        if activity_types:
            conditions.append(ActivityLogModel.activity_type.in_(activity_types))
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(desc(ActivityLogModel.created_at))
        query = query.limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        activities = result.scalars().all()
        
        return [activity.to_entity() for activity in activities]
    
    async def get_activities_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        activity_types: Optional[List[ActivityType]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[ActivityLog]:
        """Get activities within a date range"""
        query = select(ActivityLogModel).where(
            and_(
                ActivityLogModel.created_at >= start_date,
                ActivityLogModel.created_at <= end_date
            )
        )
        
        if tenant_id:
            query = query.where(ActivityLogModel.tenant_id == tenant_id)
        if user_id:
            query = query.where(ActivityLogModel.user_id == user_id)
        if activity_types:
            query = query.where(ActivityLogModel.activity_type.in_(activity_types))
        
        query = query.order_by(desc(ActivityLogModel.created_at))
        query = query.limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        activities = result.scalars().all()
        
        return [activity.to_entity() for activity in activities]
    
    async def count_activities(
        self,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        activity_types: Optional[List[ActivityType]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> int:
        """Count activities with optional filters"""
        query = select(func.count(ActivityLogModel.id))
        
        conditions = []
        if tenant_id:
            conditions.append(ActivityLogModel.tenant_id == tenant_id)
        if user_id:
            conditions.append(ActivityLogModel.user_id == user_id)
        if activity_types:
            conditions.append(ActivityLogModel.activity_type.in_(activity_types))
        if start_date:
            conditions.append(ActivityLogModel.created_at >= start_date)
        if end_date:
            conditions.append(ActivityLogModel.created_at <= end_date)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        result = await self.session.execute(query)
        return result.scalar() or 0
    
    async def get_activity_stats(
        self,
        tenant_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get aggregated activity statistics"""
        base_query = select(ActivityLogModel)
        
        conditions = []
        if tenant_id:
            conditions.append(ActivityLogModel.tenant_id == tenant_id)
        if start_date:
            conditions.append(ActivityLogModel.created_at >= start_date)
        if end_date:
            conditions.append(ActivityLogModel.created_at <= end_date)
        
        if conditions:
            base_query = base_query.where(and_(*conditions))
        
        # Count by activity type
        type_counts_query = select(
            ActivityLogModel.activity_type,
            func.count(ActivityLogModel.id).label('count')
        )
        if conditions:
            type_counts_query = type_counts_query.where(and_(*conditions))
        type_counts_query = type_counts_query.group_by(ActivityLogModel.activity_type)
        
        type_counts_result = await self.session.execute(type_counts_query)
        type_counts = {row[0].value: row[1] for row in type_counts_result}
        
        # Total count
        total_query = select(func.count(ActivityLogModel.id))
        if conditions:
            total_query = total_query.where(and_(*conditions))
        total_result = await self.session.execute(total_query)
        total_count = total_result.scalar() or 0
        
        # Most active users
        user_activity_query = select(
            ActivityLogModel.user_id,
            func.count(ActivityLogModel.id).label('count')
        ).where(ActivityLogModel.user_id.isnot(None))
        if tenant_id:
            user_activity_query = user_activity_query.where(ActivityLogModel.tenant_id == tenant_id)
        if start_date:
            user_activity_query = user_activity_query.where(ActivityLogModel.created_at >= start_date)
        if end_date:
            user_activity_query = user_activity_query.where(ActivityLogModel.created_at <= end_date)
        user_activity_query = user_activity_query.group_by(ActivityLogModel.user_id)
        user_activity_query = user_activity_query.order_by(desc('count')).limit(5)
        
        user_activity_result = await self.session.execute(user_activity_query)
        most_active_users = [
            {"user_id": str(row[0]), "activity_count": row[1]}
            for row in user_activity_result
        ]
        
        return {
            "total_activities": total_count,
            "activities_by_type": type_counts,
            "most_active_users": most_active_users
        }
    
    async def delete_old_activities(
        self,
        older_than: datetime,
        tenant_id: Optional[UUID] = None
    ) -> int:
        """Delete activities older than specified date. Returns count of deleted records."""
        query = select(ActivityLogModel).where(ActivityLogModel.created_at < older_than)
        
        if tenant_id:
            query = query.where(ActivityLogModel.tenant_id == tenant_id)
        
        result = await self.session.execute(query)
        activities_to_delete = result.scalars().all()
        
        count = len(activities_to_delete)
        for activity in activities_to_delete:
            await self.session.delete(activity)
        
        await self.session.commit()
        
        logger.info(
            "Deleted old activities",
            count=count,
            older_than=older_than.isoformat(),
            tenant_id=str(tenant_id) if tenant_id else None
        )
        
        return count
    
    async def log_user_activity(
        self,
        tenant_id: Optional[UUID],
        user_id: UUID,
        activity_type: ActivityType,
        title: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> ActivityLog:
        """Convenience method to log user activity"""
        activity = ActivityLog.create_user_activity(
            tenant_id=tenant_id,
            user_id=user_id,
            activity_type=activity_type,
            title=title,
            description=description,
            metadata=metadata,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return await self.create(activity)
    
    async def log_system_activity(
        self,
        tenant_id: Optional[UUID],
        activity_type: ActivityType,
        title: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ActivityLog:
        """Convenience method to log system activity"""
        activity = ActivityLog.create_system_activity(
            tenant_id=tenant_id,
            activity_type=activity_type,
            title=title,
            description=description,
            metadata=metadata
        )
        return await self.create(activity)