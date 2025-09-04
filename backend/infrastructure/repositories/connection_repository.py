from domain.entities.customer_connection import CustomerConnection
from infrastructure.database.models.connection_model import ConnectionModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from typing import List
from shared.security import password_encryptor
import structlog

logger = structlog.get_logger()


class ConnectionRepository:
    """Repository for customer connection persistence operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_tenant(self, tenant_id: UUID) -> List[CustomerConnection]:
        """Get all connections for a tenant."""
        try:
            result = await self.session.execute(
                select(ConnectionModel).where(ConnectionModel.tenant_id == tenant_id)
            )
            models = result.scalars().all()
            
            # Convert models to domain entities
            return [self._model_to_entity(model) for model in models]
        except Exception as e:
            logger.error("Failed to get connections by tenant", tenant_id=tenant_id, error=str(e))
            raise
    
    async def get_active_connections(self, tenant_id: UUID) -> List[CustomerConnection]:
        """Get all active connections for a tenant."""
        try:
            result = await self.session.execute(
                select(ConnectionModel).where(
                    ConnectionModel.tenant_id == tenant_id,
                    ConnectionModel.is_active == True,
                    ConnectionModel.status == "active"
                )
            )
            models = result.scalars().all()
            
            # Convert models to domain entities
            return [self._model_to_entity(model) for model in models]
        except Exception as e:
            logger.error("Failed to get active connections", tenant_id=tenant_id, error=str(e))
            raise
    
    async def get_all(self) -> List[CustomerConnection]:
        """Get all connections across all tenants (for super_admin)."""
        try:
            result = await self.session.execute(select(ConnectionModel))
            models = result.scalars().all()
            
            # Convert models to domain entities
            return [self._model_to_entity(model) for model in models]
        except Exception as e:
            logger.error("Failed to get all connections", error=str(e))
            raise
    
    def _model_to_entity(self, model: ConnectionModel) -> CustomerConnection:
        """Convert database model to domain entity."""
        from shared.constants import DatabaseType
        
        # Decrypt password if available, otherwise use plain text password
        decrypted_password = model.password
        if model.password_encrypted:
            try:
                decrypted_password = password_encryptor.decrypt(model.password_encrypted)
            except Exception:
                # Fallback to plain text password if decryption fails
                decrypted_password = model.password or ""
        
        return CustomerConnection(
            id=model.id,
            tenant_id=model.tenant_id,
            name=model.name,
            connection_type=model.connection_type,
            database_type=DatabaseType(model.database_type),
            host=model.host,
            port=model.port,
            database_name=model.database_name,
            username=model.username,
            password=decrypted_password,
            schema_name=model.schema_name,
            ssl_mode=model.ssl_mode,
            is_active=model.is_active,
            status=model.status,
            last_scan_at=model.last_scan_at,
            error_message=model.error_message,
            created_at=model.created_at,
            updated_at=model.updated_at,
            mongodb_connection_string=getattr(model, 'mongodb_connection_string', None),
            mongodb_auth_database=getattr(model, 'mongodb_auth_database', None),
            supabase_url=getattr(model, 'supabase_url', None),
            supabase_key=getattr(model, 'supabase_key', None),
            excel_file_path=getattr(model, 'excel_file_path', None),
            excel_file_data=getattr(model, 'excel_file_data', None)
        )
    
    async def create(self, **kwargs) -> CustomerConnection:
        """Create a new connection."""
        try:
            model = ConnectionModel(**kwargs)
            self.session.add(model)
            await self.session.commit()
            await self.session.refresh(model)
            return self._model_to_entity(model)
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to create connection", error=str(e))
            raise
    
    async def delete(self, connection_id: UUID) -> bool:
        """Delete a connection."""
        try:
            result = await self.session.execute(
                select(ConnectionModel).where(ConnectionModel.id == connection_id)
            )
            model = result.scalars().first()
            if model:
                await self.session.delete(model)
                await self.session.commit()
                return True
            return False
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to delete connection", connection_id=connection_id, error=str(e))
            raise
    
    async def get_by_id(self, connection_id: UUID) -> CustomerConnection:
        """Get connection by ID."""
        try:
            result = await self.session.execute(
                select(ConnectionModel).where(ConnectionModel.id == connection_id)
            )
            model = result.scalars().first()
            if model:
                return self._model_to_entity(model)
            return None
        except Exception as e:
            logger.error("Failed to get connection by ID", connection_id=connection_id, error=str(e))
            raise
    
    async def update_status(self, connection_id: UUID, status: str = None, is_active: bool = None) -> bool:
        """Update connection status and active state."""
        try:
            result = await self.session.execute(
                select(ConnectionModel).where(ConnectionModel.id == connection_id)
            )
            model = result.scalars().first()
            if model:
                if is_active is not None:
                    model.is_active = is_active
                if status is not None:
                    model.status = status
                await self.session.commit()
                return True
            return False
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to update connection status", connection_id=connection_id, error=str(e))
            raise