from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from domain.entities.activity_log import ActivityLog, ActivityType


class ActivityLogRepository(ABC):
    """Abstract repository for ActivityLog entities"""
    
    @abstractmethod
    async def create(self, activity_log: ActivityLog) -> ActivityLog:
        """Create a new activity log entry"""
        pass
    
    @abstractmethod
    async def get_by_id(self, activity_id: UUID) -> Optional[ActivityLog]:
        """Get activity log by ID"""
        pass
    
    @abstractmethod
    async def get_recent_activities(
        self,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        activity_types: Optional[List[ActivityType]] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[ActivityLog]:
        """Get recent activities with optional filters"""
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def count_activities(
        self,
        tenant_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        activity_types: Optional[List[ActivityType]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> int:
        """Count activities with optional filters"""
        pass
    
    @abstractmethod
    async def get_activity_stats(
        self,
        tenant_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get aggregated activity statistics"""
        pass
    
    @abstractmethod
    async def delete_old_activities(
        self,
        older_than: datetime,
        tenant_id: Optional[UUID] = None
    ) -> int:
        """Delete activities older than specified date. Returns count of deleted records."""
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def log_system_activity(
        self,
        tenant_id: Optional[UUID],
        activity_type: ActivityType,
        title: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ActivityLog:
        """Convenience method to log system activity"""
        pass