from domain.entities.tenant import Tenant
from infrastructure.database.models.tenant_model import TenantModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from uuid import UUID
import structlog

logger = structlog.get_logger()


class TenantRepository:
    """Repository for tenant persistence operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    def _model_to_entity(self, model: TenantModel) -> Tenant:
        """Convert database model to domain entity."""
        return Tenant(
            id=model.id,
            name=model.name,
            description=model.description,
            is_active=model.is_active,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
    
    def _entity_to_model(self, entity: Tenant) -> TenantModel:
        """Convert domain entity to database model."""
        return TenantModel(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            is_active=entity.is_active,
            created_by=entity.created_by,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
    
    async def find_by_name(self, name: str) -> Optional[Tenant]:
        """Find tenant by name."""
        try:
            result = await self.session.execute(
                select(TenantModel).where(TenantModel.name == name)
            )
            model = result.scalar_one_or_none()
            return self._model_to_entity(model) if model else None
        except Exception as e:
            logger.error("Failed to find tenant by name", name=name, error=str(e))
            raise
    
    async def get_active_tenants(self) -> List[Tenant]:
        """Get all active tenants."""
        try:
            result = await self.session.execute(
                select(TenantModel).where(TenantModel.is_active == True)
            )
            models = result.scalars().all()
            return [self._model_to_entity(model) for model in models]
        except Exception as e:
            logger.error("Failed to get active tenants", error=str(e))
            raise
    
    async def get_by_id(self, tenant_id: UUID) -> Optional[Tenant]:
        """Get tenant by ID."""
        try:
            result = await self.session.execute(
                select(TenantModel).where(TenantModel.id == tenant_id)
            )
            model = result.scalar_one_or_none()
            return self._model_to_entity(model) if model else None
        except Exception as e:
            logger.error("Failed to get tenant by ID", tenant_id=tenant_id, error=str(e))
            raise
    
    async def get_by_name(self, name: str) -> Optional[Tenant]:
        """Get tenant by name."""
        return await self.find_by_name(name)
    
    async def get_by_user(self, user_id: UUID) -> List[Tenant]:
        """Get tenants created by or accessible to a user."""
        try:
            result = await self.session.execute(
                select(TenantModel).where(TenantModel.created_by == user_id)
            )
            models = result.scalars().all()
            return [self._model_to_entity(model) for model in models]
        except Exception as e:
            logger.error("Failed to get tenants by user", user_id=user_id, error=str(e))
            raise
    
    async def get_all(self) -> List[Tenant]:
        """Get all tenants."""
        try:
            result = await self.session.execute(select(TenantModel))
            models = result.scalars().all()
            return [self._model_to_entity(model) for model in models]
        except Exception as e:
            logger.error("Failed to get all tenants", error=str(e))
            raise
    
    async def create(self, tenant: Tenant) -> Tenant:
        """Create a new tenant."""
        try:
            model = self._entity_to_model(tenant)
            self.session.add(model)
            await self.session.commit()
            await self.session.refresh(model)
            logger.info("Tenant created", tenant_id=model.id, name=model.name)
            return self._model_to_entity(model)
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to create tenant", error=str(e))
            raise
    
    async def update(self, tenant: Tenant) -> Tenant:
        """Update an existing tenant."""
        try:
            # Find existing model and update it
            result = await self.session.execute(
                select(TenantModel).where(TenantModel.id == tenant.id)
            )
            model = result.scalar_one_or_none()
            
            if model:
                model.name = tenant.name
                model.description = tenant.description
                model.is_active = tenant.is_active
                model.created_by = tenant.created_by
                
                await self.session.commit()
                await self.session.refresh(model)
                logger.info("Tenant updated", tenant_id=model.id)
                return self._model_to_entity(model)
            else:
                raise ValueError(f"Tenant with ID {tenant.id} not found")
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to update tenant", tenant_id=tenant.id, error=str(e))
            raise
    
    async def delete(self, tenant_id: UUID) -> bool:
        """Delete a tenant."""
        try:
            result = await self.session.execute(
                select(TenantModel).where(TenantModel.id == tenant_id)
            )
            model = result.scalar_one_or_none()
            
            if model:
                await self.session.delete(model)
                await self.session.commit()
                logger.info("Tenant deleted", tenant_id=tenant_id)
                return True
            
            return False
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to delete tenant", tenant_id=tenant_id, error=str(e))
            raise