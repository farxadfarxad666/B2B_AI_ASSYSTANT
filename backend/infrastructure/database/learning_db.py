"""Learning database connection for AI intelligence features."""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from typing import AsyncGenerator
import os
import structlog

logger = structlog.get_logger()

# Learning database configuration
LEARNING_DB_URL = os.getenv(
    'AI_LEARNING_DB_URL', 
    'postgresql+asyncpg://ai_learn:learn_secure_2024@ai-learning-postgres:5432/ai_learning'
)

class LearningDatabase:
    """Database connection for AI learning features."""
    
    def __init__(self):
        self.engine = create_async_engine(
            LEARNING_DB_URL,
            echo=False,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True
        )
        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        logger.info("Learning database connection initialized", url=LEARNING_DB_URL)
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session."""
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def close(self):
        """Close database connection."""
        await self.engine.dispose()
        logger.info("Learning database connection closed")

# Global instance
learning_db = LearningDatabase()

async def get_learning_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to get learning database session."""
    async for session in learning_db.get_session():
        yield session