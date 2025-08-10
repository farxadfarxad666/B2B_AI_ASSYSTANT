from .base import BaseDatabase
from config import settings
from fastapi import Depends
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

class InternalDatabase(BaseDatabase):
    """Internal Neon database for application metadata."""
    
    def __init__(self):
        super().__init__(settings.internal_database_url)


# Global instance
internal_db = InternalDatabase()


async def get_internal_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to get internal database session."""
    async for session in internal_db.get_session():
        yield session