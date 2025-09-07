"""
Settings Repository Interface
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from uuid import UUID
from domain.entities.settings import Settings, SettingsLevel, SettingsCategory, SettingsHistory


class SettingsRepository(ABC):
    """Abstract repository for settings management"""
    
    @abstractmethod
    async def get_by_id(self, settings_id: UUID) -> Optional[Settings]:
        """Get settings by ID"""
        pass
    
    @abstractmethod
    async def get_by_entity(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        category: Optional[SettingsCategory] = None
    ) -> List[Settings]:
        """Get all settings for an entity (tenant, user, etc.)"""
        pass
    
    @abstractmethod
    async def get_by_category(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        category: SettingsCategory
    ) -> Optional[Settings]:
        """Get settings for a specific category"""
        pass
    
    @abstractmethod
    async def create(self, settings: Settings) -> Settings:
        """Create new settings"""
        pass
    
    @abstractmethod
    async def update(self, settings: Settings) -> Settings:
        """Update existing settings"""
        pass
    
    @abstractmethod
    async def delete(self, settings_id: UUID) -> bool:
        """Delete settings"""
        pass
    
    @abstractmethod
    async def get_merged_settings(
        self,
        user_id: UUID,
        tenant_id: UUID,
        category: SettingsCategory
    ) -> Dict[str, Any]:
        """Get merged settings from all levels (system -> tenant -> user)"""
        pass
    
    @abstractmethod
    async def bulk_update(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        updates: Dict[SettingsCategory, Dict[str, Any]]
    ) -> List[Settings]:
        """Bulk update multiple categories"""
        pass
    
    @abstractmethod
    async def copy_settings(
        self,
        source_entity_id: UUID,
        target_entity_id: UUID,
        level: SettingsLevel,
        categories: Optional[List[SettingsCategory]] = None
    ) -> List[Settings]:
        """Copy settings from one entity to another"""
        pass
    
    @abstractmethod
    async def get_default_settings(
        self,
        level: SettingsLevel,
        category: Optional[SettingsCategory] = None
    ) -> Dict[str, Any]:
        """Get default settings for a level and category"""
        pass
    
    # Settings History Methods
    @abstractmethod
    async def save_history(self, history: SettingsHistory) -> SettingsHistory:
        """Save settings change history"""
        pass
    
    @abstractmethod
    async def get_history(
        self,
        settings_id: UUID,
        limit: int = 50
    ) -> List[SettingsHistory]:
        """Get settings change history"""
        pass
    
    @abstractmethod
    async def rollback_settings(
        self,
        settings_id: UUID,
        version: int
    ) -> Optional[Settings]:
        """Rollback settings to a previous version"""
        pass
    
    # Search and Filter Methods
    @abstractmethod
    async def search_settings(
        self,
        level: Optional[SettingsLevel] = None,
        category: Optional[SettingsCategory] = None,
        key_pattern: Optional[str] = None,
        value_pattern: Optional[str] = None
    ) -> List[Settings]:
        """Search settings by various criteria"""
        pass
    
    @abstractmethod
    async def get_settings_by_value(
        self,
        key: str,
        value: Any,
        category: Optional[SettingsCategory] = None
    ) -> List[Settings]:
        """Find all settings with a specific key-value pair"""
        pass
    
    # Validation and Compliance
    @abstractmethod
    async def validate_settings(
        self,
        settings: Settings
    ) -> List[str]:
        """Validate settings against business rules"""
        pass
    
    @abstractmethod
    async def check_compliance(
        self,
        tenant_id: UUID,
        compliance_framework: str
    ) -> Dict[str, Any]:
        """Check if settings meet compliance requirements"""
        pass
    
    # Import/Export Methods
    @abstractmethod
    async def export_settings(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        format: str = "json"
    ) -> str:
        """Export settings to a specific format"""
        pass
    
    @abstractmethod
    async def import_settings(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        data: str,
        format: str = "json",
        merge: bool = True
    ) -> List[Settings]:
        """Import settings from external data"""
        pass