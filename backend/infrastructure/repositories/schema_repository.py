from domain.entities.schema_info import SchemaInfo, TableInfo, ColumnInfo
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from typing import List
import structlog

logger = structlog.get_logger()


class SchemaRepository:
    """Repository for schema information persistence operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_connection(self, connection_id: UUID) -> List[SchemaInfo]:
        """Get schemas by connection ID."""
        try:
            result = await self.session.execute(
                select(SchemaInfo).where(SchemaInfo.connection_id == connection_id)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get schemas by connection", connection_id=connection_id, error=str(e))
            raise
    
    async def get_tables_by_schema(self, schema_id: UUID) -> List[TableInfo]:
        """Get tables by schema ID."""
        try:
            result = await self.session.execute(
                select(TableInfo).where(TableInfo.schema_id == schema_id)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get tables by schema", schema_id=schema_id, error=str(e))
            raise
    
    async def get_columns_by_table(self, table_id: UUID) -> List[ColumnInfo]:
        """Get columns by table ID."""
        try:
            result = await self.session.execute(
                select(ColumnInfo).where(ColumnInfo.table_id == table_id)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to get columns by table", table_id=table_id, error=str(e))
            raise
    
    async def search_tables(self, connection_id: UUID, search_term: str) -> List[TableInfo]:
        """Search tables by name within a connection."""
        try:
            result = await self.session.execute(
                select(TableInfo)
                .join(SchemaInfo)
                .where(
                    SchemaInfo.connection_id == connection_id,
                    TableInfo.name.ilike(f"%{search_term}%")
                )
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error("Failed to search tables", connection_id=connection_id, search_term=search_term, error=str(e))
            raise