"""
Settings Repository Implementation
Concrete implementation of the SettingsRepository interface
"""

from typing import Optional, List, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, update, delete
from sqlalchemy.orm import selectinload
import json
from datetime import datetime, timezone

from domain.entities.settings import Settings, SettingsLevel, SettingsCategory, SettingsHistory
from domain.repositories.settings_repository import SettingsRepository as ISettingsRepository
from infrastructure.database.models.settings_model import (
    SettingsModel, 
    SettingsHistoryModel, 
    SettingsDefaultsModel,
    SettingsLevel as DBSettingsLevel,
    SettingsCategory as DBSettingsCategory
)


class SettingsRepository(ISettingsRepository):
    """Concrete implementation of Settings Repository"""
    
    def __init__(self, db: AsyncSession):
        """Initialize with database session"""
        self.db = db
    
    def _model_to_entity(self, model: SettingsModel) -> Settings:
        """Convert database model to domain entity"""
        return Settings(
            id=model.id,
            level=SettingsLevel(model.level.value),
            entity_id=model.entity_id,
            category=SettingsCategory(model.category.value),
            settings_data=model.settings_data or {},
            is_active=model.is_active,
            is_inherited=model.is_inherited,
            version=model.version,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
            updated_by=model.updated_by
        )
    
    def _entity_to_model(self, entity: Settings) -> SettingsModel:
        """Convert domain entity to database model"""
        model = SettingsModel()
        if entity.id:
            model.id = entity.id
        model.level = DBSettingsLevel(entity.level.value)
        model.entity_id = entity.entity_id
        model.category = DBSettingsCategory(entity.category.value)
        model.settings_data = entity.settings_data
        model.is_active = entity.is_active
        model.is_inherited = entity.is_inherited
        model.version = entity.version
        model.created_by = entity.created_by
        model.updated_by = entity.updated_by
        return model
    
    async def get_by_id(self, settings_id: UUID) -> Optional[Settings]:
        """Get settings by ID"""
        result = await self.db.execute(
            select(SettingsModel).where(SettingsModel.id == settings_id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def get_by_entity(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        category: Optional[SettingsCategory] = None
    ) -> List[Settings]:
        """Get all settings for an entity"""
        query = select(SettingsModel).where(
            and_(
                SettingsModel.level == DBSettingsLevel(level.value),
                SettingsModel.entity_id == entity_id,
                SettingsModel.is_active == True
            )
        )
        
        if category:
            query = query.where(SettingsModel.category == DBSettingsCategory(category.value))
        
        result = await self.db.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def get_by_category(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        category: SettingsCategory
    ) -> Optional[Settings]:
        """Get settings for a specific category"""
        result = await self.db.execute(
            select(SettingsModel).where(
                and_(
                    SettingsModel.level == DBSettingsLevel(level.value),
                    SettingsModel.entity_id == entity_id,
                    SettingsModel.category == DBSettingsCategory(category.value),
                    SettingsModel.is_active == True
                )
            )
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def create(self, settings: Settings) -> Settings:
        """Create new settings"""
        model = self._entity_to_model(settings)
        self.db.add(model)
        await self.db.commit()
        await self.db.refresh(model)
        return self._model_to_entity(model)
    
    async def update(self, settings: Settings) -> Settings:
        """Update existing settings"""
        result = await self.db.execute(
            select(SettingsModel).where(SettingsModel.id == settings.id)
        )
        model = result.scalar_one_or_none()
        
        if not model:
            raise ValueError(f"Settings with id {settings.id} not found")
        
        # Update fields
        model.settings_data = settings.settings_data
        model.is_active = settings.is_active
        model.is_inherited = settings.is_inherited
        model.version = model.version + 1
        model.updated_by = settings.updated_by
        model.updated_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(model)
        return self._model_to_entity(model)
    
    async def delete(self, settings_id: UUID) -> bool:
        """Delete settings"""
        result = await self.db.execute(
            delete(SettingsModel).where(SettingsModel.id == settings_id)
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def get_merged_settings(
        self,
        user_id: UUID,
        tenant_id: UUID,
        category: SettingsCategory
    ) -> Dict[str, Any]:
        """Get merged settings from all levels (system -> tenant -> user)"""
        # Get system-level settings (use a fixed UUID for system)
        system_uuid = UUID('00000000-0000-0000-0000-000000000000')
        
        # Get settings from all levels
        system_settings = await self.get_by_category(
            SettingsLevel.SYSTEM, system_uuid, category
        )
        tenant_settings = await self.get_by_category(
            SettingsLevel.TENANT, tenant_id, category
        )
        user_settings = await self.get_by_category(
            SettingsLevel.USER, user_id, category
        )
        
        # Merge settings (system -> tenant -> user)
        merged = {}
        
        # Start with defaults or empty dict
        defaults = await self.get_default_settings(SettingsLevel.SYSTEM, category)
        if defaults:
            merged.update(defaults)
        
        # Apply system settings
        if system_settings and system_settings.settings_data:
            merged.update(system_settings.settings_data)
        
        # Apply tenant settings
        if tenant_settings and tenant_settings.settings_data:
            merged.update(tenant_settings.settings_data)
        
        # Apply user settings
        if user_settings and user_settings.settings_data:
            merged.update(user_settings.settings_data)
        
        return merged
    
    async def bulk_update(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        updates: Dict[SettingsCategory, Dict[str, Any]]
    ) -> List[Settings]:
        """Bulk update multiple categories"""
        updated_settings = []
        
        for category, data in updates.items():
            settings = await self.get_by_category(level, entity_id, category)
            
            if settings:
                settings.settings_data.update(data)
                updated = await self.update(settings)
            else:
                new_settings = Settings(
                    level=level,
                    entity_id=entity_id,
                    category=category,
                    settings_data=data,
                    is_active=True,
                    is_inherited=False,
                    version=1
                )
                updated = await self.create(new_settings)
            
            updated_settings.append(updated)
        
        return updated_settings
    
    async def copy_settings(
        self,
        source_entity_id: UUID,
        target_entity_id: UUID,
        level: SettingsLevel,
        categories: Optional[List[SettingsCategory]] = None
    ) -> List[Settings]:
        """Copy settings from one entity to another"""
        source_settings = await self.get_by_entity(level, source_entity_id, None)
        
        if categories:
            source_settings = [s for s in source_settings if s.category in categories]
        
        copied_settings = []
        for settings in source_settings:
            new_settings = Settings(
                level=level,
                entity_id=target_entity_id,
                category=settings.category,
                settings_data=settings.settings_data.copy(),
                is_active=True,
                is_inherited=True,
                version=1
            )
            copied = await self.create(new_settings)
            copied_settings.append(copied)
        
        return copied_settings
    
    async def get_default_settings(
        self,
        level: SettingsLevel,
        category: Optional[SettingsCategory] = None
    ) -> Dict[str, Any]:
        """Get default settings for a level and category"""
        # For now, return hardcoded defaults
        # In production, these would come from SettingsDefaultsModel
        defaults = {
            SettingsCategory.GENERAL: {
                'organization_name': '',
                'timezone': 'UTC',
                'language': 'en',
                'currency': 'USD',
                'date_format': 'YYYY-MM-DD',
                'time_format': '24h',
                'default_page_size': 50,
                'session_timeout_minutes': 30,
                'enable_telemetry': False,
                'maintenance_mode': False
            },
            SettingsCategory.SECURITY: {
                'enforce_mfa': False,
                'sso_enabled': False,
                'password_min_length': 8,
                'password_require_uppercase': True,
                'password_require_lowercase': True,
                'password_require_numbers': True,
                'password_require_special': True,
                'session_timeout': 1800,
                'max_login_attempts': 5,
                'lockout_duration': 900
            },
            SettingsCategory.PERFORMANCE: {
                'query_timeout': 30,
                'max_concurrent_queries': 10,
                'cache_enabled': True,
                'cache_ttl': 3600,
                'rate_limit_enabled': True,
                'rate_limit_requests': 100,
                'rate_limit_window': 60
            }
        }
        
        if category:
            return defaults.get(category, {})
        return defaults
    
    async def save_history(self, history: SettingsHistory) -> SettingsHistory:
        """Save settings change history"""
        model = SettingsHistoryModel(
            settings_id=history.settings_id,
            old_value=history.old_value,
            new_value=history.new_value,
            changes=history.changes,
            changed_by=history.changed_by,
            change_reason=history.change_reason
        )
        self.db.add(model)
        await self.db.commit()
        await self.db.refresh(model)
        
        history.id = model.id
        history.created_at = model.created_at
        return history
    
    async def get_history(
        self,
        settings_id: UUID,
        limit: int = 50
    ) -> List[SettingsHistory]:
        """Get settings change history"""
        result = await self.db.execute(
            select(SettingsHistoryModel)
            .where(SettingsHistoryModel.settings_id == settings_id)
            .order_by(SettingsHistoryModel.created_at.desc())
            .limit(limit)
        )
        models = result.scalars().all()
        
        return [
            SettingsHistory(
                id=model.id,
                settings_id=model.settings_id,
                old_value=model.old_value,
                new_value=model.new_value,
                changes=model.changes,
                changed_by=model.changed_by,
                change_reason=model.change_reason,
                created_at=model.created_at
            )
            for model in models
        ]
    
    async def rollback_settings(
        self,
        settings_id: UUID,
        version: int
    ) -> Optional[Settings]:
        """Rollback settings to a previous version"""
        # Get the history entry for the target version
        history_entries = await self.get_history(settings_id, limit=100)
        
        # Find the state at the target version
        target_state = None
        for entry in history_entries:
            if entry.old_value.get('version') == version:
                target_state = entry.old_value
                break
        
        if not target_state:
            return None
        
        # Update the current settings
        settings = await self.get_by_id(settings_id)
        if settings:
            settings.settings_data = target_state.get('settings_data', {})
            return await self.update(settings)
        
        return None
    
    async def search_settings(
        self,
        level: Optional[SettingsLevel] = None,
        category: Optional[SettingsCategory] = None,
        key_pattern: Optional[str] = None,
        value_pattern: Optional[str] = None
    ) -> List[Settings]:
        """Search settings by various criteria"""
        query = select(SettingsModel).where(SettingsModel.is_active == True)
        
        if level:
            query = query.where(SettingsModel.level == DBSettingsLevel(level.value))
        
        if category:
            query = query.where(SettingsModel.category == DBSettingsCategory(category.value))
        
        result = await self.db.execute(query)
        models = result.scalars().all()
        
        # Filter by key/value patterns if provided
        filtered_models = []
        for model in models:
            if key_pattern or value_pattern:
                settings_str = json.dumps(model.settings_data)
                if key_pattern and key_pattern in settings_str:
                    filtered_models.append(model)
                elif value_pattern and value_pattern in settings_str:
                    filtered_models.append(model)
            else:
                filtered_models.append(model)
        
        return [self._model_to_entity(model) for model in filtered_models]
    
    async def get_settings_by_value(
        self,
        key: str,
        value: Any,
        category: Optional[SettingsCategory] = None
    ) -> List[Settings]:
        """Find all settings with a specific key-value pair"""
        query = select(SettingsModel).where(SettingsModel.is_active == True)
        
        if category:
            query = query.where(SettingsModel.category == DBSettingsCategory(category.value))
        
        result = await self.db.execute(query)
        models = result.scalars().all()
        
        # Filter by key-value
        matching_models = []
        for model in models:
            if model.settings_data and model.settings_data.get(key) == value:
                matching_models.append(model)
        
        return [self._model_to_entity(model) for model in matching_models]
    
    async def validate_settings(self, settings: Settings) -> List[str]:
        """Validate settings against business rules"""
        errors = []
        
        # Basic validation
        if not settings.entity_id:
            errors.append("Entity ID is required")
        
        if not settings.level:
            errors.append("Settings level is required")
        
        if not settings.category:
            errors.append("Settings category is required")
        
        # Validate specific settings based on category
        if settings.category == SettingsCategory.GENERAL:
            data = settings.settings_data
            if data.get('session_timeout_minutes', 30) < 5:
                errors.append("Session timeout must be at least 5 minutes")
            if data.get('default_page_size', 50) < 10:
                errors.append("Page size must be at least 10")
        
        return errors
    
    async def check_compliance(
        self,
        entity_id: UUID,
        level: SettingsLevel
    ) -> Dict[str, Any]:
        """Check settings compliance"""
        # This would check against compliance rules
        # For now, return basic compliance check
        settings = await self.get_by_entity(level, entity_id)
        
        compliance = {
            'compliant': True,
            'issues': [],
            'recommendations': []
        }
        
        # Check for required settings
        required_categories = [SettingsCategory.SECURITY, SettingsCategory.DATA_GOVERNANCE]
        existing_categories = [s.category for s in settings]
        
        for required in required_categories:
            if required not in existing_categories:
                compliance['compliant'] = False
                compliance['issues'].append(f"Missing required category: {required.value}")
        
        return compliance
    
    async def export_settings(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        format: str = "json"
    ) -> str:
        """Export settings to a specific format"""
        settings = await self.get_by_entity(level, entity_id)
        
        if format == "json":
            export_data = {
                "level": level.value,
                "entity_id": str(entity_id),
                "settings": []
            }
            
            for setting in settings:
                export_data["settings"].append({
                    "category": setting.category.value,
                    "settings_data": setting.settings_data,
                    "is_active": setting.is_active,
                    "is_inherited": setting.is_inherited,
                    "version": setting.version
                })
            
            return json.dumps(export_data, indent=2)
        
        elif format == "yaml":
            # Would implement YAML export here
            raise NotImplementedError("YAML export not yet implemented")
        
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    async def import_settings(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        data: str,
        format: str = "json",
        merge: bool = True
    ) -> List[Settings]:
        """Import settings from external data"""
        if format == "json":
            import_data = json.loads(data)
            
            imported_settings = []
            for setting_data in import_data.get("settings", []):
                category = SettingsCategory(setting_data["category"])
                
                if merge:
                    # Try to get existing settings
                    existing = await self.get_by_category(level, entity_id, category)
                    if existing:
                        # Merge with existing
                        existing.settings_data.update(setting_data["settings_data"])
                        updated = await self.update(existing)
                        imported_settings.append(updated)
                    else:
                        # Create new
                        new_settings = Settings(
                            level=level,
                            entity_id=entity_id,
                            category=category,
                            settings_data=setting_data["settings_data"],
                            is_active=setting_data.get("is_active", True),
                            is_inherited=setting_data.get("is_inherited", False),
                            version=1
                        )
                        created = await self.create(new_settings)
                        imported_settings.append(created)
                else:
                    # Replace existing
                    existing = await self.get_by_category(level, entity_id, category)
                    if existing:
                        await self.delete(existing.id)
                    
                    new_settings = Settings(
                        level=level,
                        entity_id=entity_id,
                        category=category,
                        settings_data=setting_data["settings_data"],
                        is_active=setting_data.get("is_active", True),
                        is_inherited=setting_data.get("is_inherited", False),
                        version=1
                    )
                    created = await self.create(new_settings)
                    imported_settings.append(created)
            
            return imported_settings
        
        elif format == "yaml":
            # Would implement YAML import here
            raise NotImplementedError("YAML import not yet implemented")
        
        else:
            raise ValueError(f"Unsupported import format: {format}")