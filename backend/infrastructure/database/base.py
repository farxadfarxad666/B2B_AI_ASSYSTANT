from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from typing import AsyncGenerator
import structlog

logger = structlog.get_logger()


class Base(DeclarativeBase):
    pass


class BaseDatabase:
    def __init__(self, database_url: str, timeout: int = 60):
        self.database_url = database_url
        # Set connection timeout to 60 seconds by default (1 minute)
        # This is especially important for cloud databases like Supabase
        connect_args = {
            "server_settings": {
                "application_name": "b2b_ai_assistant",
                "jit": "off"
            },
            "command_timeout": timeout,  # Query execution timeout
            "timeout": timeout,  # Connection timeout for asyncpg
        }
        
        self.engine = create_async_engine(
            database_url,
            echo=False,
            pool_pre_ping=True,
            pool_recycle=3600,
            connect_args=connect_args,
            pool_timeout=timeout,  # Pool acquisition timeout
        )
        self.async_session_maker = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.async_session_maker() as session:
            try:
                yield session
            except Exception as e:
                await session.rollback()
                logger.error("Database session error", error=str(e))
                raise
            finally:
                await session.close()
    
    async def connect(self):
        """Initialize database connection pool."""
        logger.info("Database connection pool initialized", database="internal")
    
    async def disconnect(self):
        """Close database connection pool."""
        await self.engine.dispose()
        logger.info("Database connection pool closed", database="internal")
    
    async def close(self):
        """Alias for disconnect method."""
        await self.disconnect()