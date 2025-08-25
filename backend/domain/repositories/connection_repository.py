"""
Connection Repository Interface
"""

from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from domain.entities.customer_connection import CustomerConnection


class ConnectionRepository(ABC):
    """Abstract repository for database connection management"""
    
    @abstractmethod
    async def create(self, connection: CustomerConnection) -> CustomerConnection:
        """Create a new connection"""
        pass
    
    @abstractmethod
    async def get_by_id(self, connection_id: UUID) -> Optional[CustomerConnection]:
        """Get connection by ID"""
        pass
    
    @abstractmethod
    async def get_by_user_id(self, user_id: UUID) -> List[CustomerConnection]:
        """Get connections by user ID"""
        pass
    
    @abstractmethod
    async def get_all(self) -> List[CustomerConnection]:
        """Get all connections"""
        pass
    
    @abstractmethod
    async def update(self, connection: CustomerConnection) -> CustomerConnection:
        """Update connection"""
        pass
    
    @abstractmethod
    async def delete(self, connection_id: UUID) -> bool:
        """Delete connection"""
        pass