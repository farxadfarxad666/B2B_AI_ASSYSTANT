"""
Settings Schemas for API Request/Response
"""

from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field

from domain.entities.settings import SettingsLevel, SettingsCategory


class SettingsUpdateRequest(BaseModel):
    """Request model for updating settings"""
    settings_data: Dict[str, Any] = Field(..., description="Settings data to update")
    reason: Optional[str] = Field(None, description="Reason for the change")


class SettingsResponse(BaseModel):
    """Response model for settings"""
    id: UUID
    level: SettingsLevel
    entity_id: UUID
    category: SettingsCategory
    settings_data: Dict[str, Any]
    is_active: bool
    is_inherited: bool
    created_at: datetime
    updated_at: datetime
    version: int
    
    @classmethod
    def from_entity(cls, entity):
        """Create response from settings entity"""
        return cls(
            id=entity.id,
            level=entity.level,
            entity_id=entity.entity_id,
            category=entity.category,
            settings_data=entity.settings_data,
            is_active=entity.is_active,
            is_inherited=entity.is_inherited,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version
        )


class SettingsCategoryResponse(BaseModel):
    """Response model for settings category information"""
    name: str
    display_name: str
    description: str
    icon: str


class SettingsHistoryResponse(BaseModel):
    """Response model for settings history"""
    id: UUID
    settings_id: UUID
    old_value: Dict[str, Any]
    new_value: Dict[str, Any]
    changed_by: UUID
    change_reason: Optional[str]
    created_at: datetime
    changes: Dict[str, Any]
    
    @classmethod
    def from_entity(cls, entity):
        """Create response from history entity"""
        return cls(
            id=entity.id,
            settings_id=entity.settings_id,
            old_value=entity.old_value,
            new_value=entity.new_value,
            changed_by=entity.changed_by,
            change_reason=entity.change_reason,
            created_at=entity.created_at,
            changes=entity.get_changes()
        )


class SettingsSummaryResponse(BaseModel):
    """Response model for settings summary"""
    total_categories: int
    configured_categories: int
    last_updated: Optional[str]
    compliance_status: Dict[str, str]
    critical_settings: Dict[str, Any]
    recommendations: List[str]


class SettingsExportRequest(BaseModel):
    """Request model for exporting settings"""
    level: SettingsLevel
    format: str = Field("json", description="Export format (json, yaml)")
    include_defaults: bool = Field(False, description="Include default values in export")


class SettingsImportRequest(BaseModel):
    """Request model for importing settings"""
    level: SettingsLevel
    data: str = Field(..., description="Settings data to import")
    format: str = Field("json", description="Import format (json, yaml)")
    merge: bool = Field(True, description="Merge with existing settings or replace")


class SettingsCopyRequest(BaseModel):
    """Request model for copying settings"""
    source_entity_id: UUID
    target_entity_id: UUID
    level: SettingsLevel
    categories: Optional[List[SettingsCategory]] = Field(None, description="Specific categories to copy")


class SettingsValidationResponse(BaseModel):
    """Response model for settings validation"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]


class ComplianceCheckResponse(BaseModel):
    """Response model for compliance check"""
    framework: str
    is_compliant: bool
    missing_requirements: List[str]
    recommendations: List[str]