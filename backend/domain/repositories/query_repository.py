"""
Query Repository Interface
"""

from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from domain.entities.query import Query


class QueryRepository(ABC):
    """Abstract repository for query management"""
    
    @abstractmethod
    async def create(self, query: Query) -> Query:
        """Create a new query"""
        pass
    
    @abstractmethod
    async def get_by_id(self, query_id: UUID) -> Optional[Query]:
        """Get query by ID"""
        pass
    
    @abstractmethod
    async def get_by_user_id(self, user_id: UUID) -> List[Query]:
        """Get queries by user ID"""
        pass
    
    @abstractmethod
    async def get_by_connection_id(self, connection_id: UUID) -> List[Query]:
        """Get queries by connection ID"""
        pass
    
    @abstractmethod
    async def get_all(self) -> List[Query]:
        """Get all queries"""
        pass
    
    @abstractmethod
    async def update(self, query: Query) -> Query:
        """Update query"""
        pass
    
    @abstractmethod
    async def delete(self, query_id: UUID) -> bool:
        """Delete query"""
        pass