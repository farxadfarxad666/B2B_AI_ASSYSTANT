from domain.repositories.schema_repository import SchemaRepository
from domain.entities.schema_info import SchemaInfo, TableInfo, ColumnInfo
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID


class SchemaRepositoryImpl(SchemaRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, SchemaInfo)
    
    async def get_by_connection(self, connection_id: UUID) -> list[SchemaInfo]:
        result = await self.session.execute(
            select(SchemaInfo).where(SchemaInfo.connection_id == connection_id)
        )
        return list(result.scalars().all())
    
    async def get_tables_by_schema(self, schema_id: UUID) -> list[TableInfo]:
        result = await self.session.execute(
            select(TableInfo).where(TableInfo.schema_id == schema_id)
        )
        return list(result.scalars().all())
    
    async def get_columns_by_table(self, table_id: UUID) -> list[ColumnInfo]:
        result = await self.session.execute(
            select(ColumnInfo).where(ColumnInfo.table_id == table_id)
        )
        return list(result.scalars().all())
    
    async def search_tables(self, connection_id: UUID, search_term: str) -> list[TableInfo]:
        result = await self.session.execute(
            select(TableInfo)
            .join(SchemaInfo)
            .where(
                SchemaInfo.connection_id == connection_id,
                TableInfo.name.ilike(f"%{search_term}%")
            )
        )
        return list(result.scalars().all())