"""
Comprehensive Settings Service for B2B AI Assistant
Handles all settings operations with intelligent defaults, validation, and inheritance
"""

import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
from datetime import datetime, timezone

from domain.entities.settings import (
    Settings,
    SettingsLevel,
    SettingsCategory,
    SettingsHistory
)
from domain.entities.activity_log import ActivityType
from domain.repositories.settings_repository import SettingsRepository
from shared.constants import UserRole
from services.cache_service import CacheService
from services.activity_service import ActivityService

logger = logging.getLogger(__name__)


class SettingsService:
    """
    Service layer for comprehensive settings management
    Handles business logic, validation, and orchestration
    """
    
    def __init__(
        self,
        settings_repository: SettingsRepository,
        cache_service: CacheService,
        activity_service: ActivityService
    ):
        self.repository = settings_repository
        self.cache = cache_service
        self.activity = activity_service
        
        # Cache configuration
        self.CACHE_TTL = 3600  # 1 hour
        self.CACHE_PREFIX = "settings"
    
    async def get_user_settings(
        self,
        user_id: UUID,
        tenant_id: UUID,
        category: Optional[SettingsCategory] = None
    ) -> Dict[str, Any]:
        """
        Get effective settings for a user (merged from all levels)
        Priority: User > Tenant > System
        """
        cache_key = f"{self.CACHE_PREFIX}:user:{user_id}:{category or 'all'}"
        cached = await self.cache.get(cache_key)
        if cached:
            return json.loads(cached)
        
        if category:
            # Get settings for specific category
            merged = await self.repository.get_merged_settings(
                user_id=user_id,
                tenant_id=tenant_id,
                category=category
            )
        else:
            # Get all categories
            merged = {}
            for cat in SettingsCategory:
                cat_settings = await self.repository.get_merged_settings(
                    user_id=user_id,
                    tenant_id=tenant_id,
                    category=cat
                )
                merged[cat.value] = cat_settings
        
        await self.cache.set(cache_key, json.dumps(merged), self.CACHE_TTL)
        return merged
    
    async def update_user_settings(
        self,
        user_id: UUID,
        tenant_id: UUID,
        category: SettingsCategory,
        updates: Dict[str, Any],
        updated_by: UUID
    ) -> Settings:
        """Update user-level settings"""
        # Get existing or create new
        existing = await self.repository.get_by_category(
            level=SettingsLevel.USER,
            entity_id=user_id,
            category=category
        )
        
        if existing:
            # Save history
            history = SettingsHistory(
                settings_id=existing.id,
                old_value=existing.settings_data.copy(),
                new_value={**existing.settings_data, **updates},
                changed_by=updated_by,
                change_reason="User settings update"
            )
            await self.repository.save_history(history)
            
            # Update settings
            existing.update(updates, updated_by)
            result = await self.repository.update(existing)
        else:
            # Create new settings
            settings = Settings.create_default(
                level=SettingsLevel.USER,
                entity_id=user_id,
                category=category,
                created_by=updated_by
            )
            settings.update(updates, updated_by)
            result = await self.repository.create(settings)
        
        # Clear cache
        await self._clear_user_cache(user_id)
        
        # Log activity
        await self.activity.log_activity(
            activity_type=ActivityType.SETTINGS_CHANGED,
            title=f"User settings updated for {category.value}",
            description=f"Updated {len(updates)} settings in {category.value} category",
            tenant_id=tenant_id,
            user_id=updated_by,
            metadata={
                "level": "user",
                "category": category.value,
                "changes": list(updates.keys()),
                "entity_id": str(user_id)
            }
        )
        
        return result
    
    async def update_tenant_settings(
        self,
        tenant_id: UUID,
        category: SettingsCategory,
        updates: Dict[str, Any],
        updated_by: UUID,
        user_role: UserRole
    ) -> Settings:
        """Update tenant-level settings (admin only)"""
        # Check permissions
        if user_role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            raise PermissionError("Only administrators can update tenant settings")
        
        # Validate critical settings
        if category == SettingsCategory.SECURITY:
            self._validate_security_settings(updates)
        elif category == SettingsCategory.COMPLIANCE:
            self._validate_compliance_settings(updates)
        
        # Get existing or create new
        existing = await self.repository.get_by_category(
            level=SettingsLevel.TENANT,
            entity_id=tenant_id,
            category=category
        )
        
        if existing:
            # Save history
            history = SettingsHistory(
                settings_id=existing.id,
                old_value=existing.settings_data.copy(),
                new_value={**existing.settings_data, **updates},
                changed_by=updated_by,
                change_reason="Tenant settings update"
            )
            await self.repository.save_history(history)
            
            # Update settings
            existing.update(updates, updated_by)
            result = await self.repository.update(existing)
        else:
            # Create new settings
            settings = Settings.create_default(
                level=SettingsLevel.TENANT,
                entity_id=tenant_id,
                category=category,
                created_by=updated_by
            )
            settings.update(updates, updated_by)
            result = await self.repository.create(settings)
        
        # Clear all user caches for this tenant
        await self._clear_tenant_cache(tenant_id)
        
        # Log activity
        await self.activity.log_activity(
            activity_type=ActivityType.SETTINGS_CHANGED,
            title=f"Tenant settings updated for {category.value}",
            description=f"Updated {len(updates)} settings in {category.value} category",
            tenant_id=tenant_id,
            user_id=updated_by,
            metadata={
                "level": "tenant",
                "category": category.value,
                "changes": list(updates.keys()),
                "entity_id": str(tenant_id)
            }
        )
        
        # Send notifications for critical changes
        if category in [SettingsCategory.SECURITY, SettingsCategory.COMPLIANCE]:
            await self._notify_critical_changes(tenant_id, category, updates)
        
        return result
    
    async def update_system_settings(
        self,
        category: SettingsCategory,
        updates: Dict[str, Any],
        updated_by: UUID,
        user_role: UserRole
    ) -> Settings:
        """Update system-level settings (super admin only)"""
        # Check permissions
        if user_role != UserRole.SUPER_ADMIN:
            raise PermissionError("Only super administrators can update system settings")
        
        # System entity ID (could be a fixed UUID or derived)
        system_id = UUID("00000000-0000-0000-0000-000000000000")
        
        # Get existing or create new
        existing = await self.repository.get_by_category(
            level=SettingsLevel.SYSTEM,
            entity_id=system_id,
            category=category
        )
        
        if existing:
            # Save history with detailed reason
            history = SettingsHistory(
                settings_id=existing.id,
                old_value=existing.settings_data.copy(),
                new_value={**existing.settings_data, **updates},
                changed_by=updated_by,
                change_reason=f"System settings update by super admin"
            )
            await self.repository.save_history(history)
            
            existing.update(updates, updated_by)
            result = await self.repository.update(existing)
        else:
            settings = Settings.create_default(
                level=SettingsLevel.SYSTEM,
                entity_id=system_id,
                category=category,
                created_by=updated_by
            )
            settings.update(updates, updated_by)
            result = await self.repository.create(settings)
        
        # Clear all caches
        await self._clear_all_cache()
        
        # Log critical system change
        logger.warning(f"System settings updated: category={category.value}, by={updated_by}")
        
        return result
    
    async def reset_to_defaults(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        category: SettingsCategory,
        reset_by: UUID
    ) -> Settings:
        """Reset settings to default values"""
        settings = await self.repository.get_by_category(level, entity_id, category)
        
        if settings:
            # Save history before reset
            history = SettingsHistory(
                settings_id=settings.id,
                old_value=settings.settings_data.copy(),
                new_value=Settings.DEFAULT_SETTINGS[category].copy(),
                changed_by=reset_by,
                change_reason="Reset to defaults"
            )
            await self.repository.save_history(history)
            
            settings.reset_to_defaults(category)
            result = await self.repository.update(settings)
        else:
            result = await self.repository.create(
                Settings.create_default(level, entity_id, category, reset_by)
            )
        
        # Clear appropriate cache
        if level == SettingsLevel.USER:
            await self._clear_user_cache(entity_id)
        elif level == SettingsLevel.TENANT:
            await self._clear_tenant_cache(entity_id)
        else:
            await self._clear_all_cache()
        
        return result
    
    async def get_settings_history(
        self,
        settings_id: UUID,
        limit: int = 50
    ) -> List[SettingsHistory]:
        """Get change history for settings"""
        return await self.repository.get_history(settings_id, limit)
    
    async def rollback_settings(
        self,
        settings_id: UUID,
        version: int,
        rollback_by: UUID
    ) -> Optional[Settings]:
        """Rollback settings to a previous version"""
        result = await self.repository.rollback_settings(settings_id, version)
        
        if result:
            # Save rollback as history
            history = SettingsHistory(
                settings_id=settings_id,
                old_value={},
                new_value=result.settings_data,
                changed_by=rollback_by,
                change_reason=f"Rollback to version {version}"
            )
            await self.repository.save_history(history)
            
            # Clear relevant caches
            if result.level == SettingsLevel.USER:
                await self._clear_user_cache(result.entity_id)
            elif result.level == SettingsLevel.TENANT:
                await self._clear_tenant_cache(result.entity_id)
            else:
                await self._clear_all_cache()
        
        return result
    
    async def copy_settings(
        self,
        source_entity_id: UUID,
        target_entity_id: UUID,
        level: SettingsLevel,
        categories: Optional[List[SettingsCategory]] = None,
        copied_by: UUID = None
    ) -> List[Settings]:
        """Copy settings from one entity to another"""
        result = await self.repository.copy_settings(
            source_entity_id=source_entity_id,
            target_entity_id=target_entity_id,
            level=level,
            categories=categories
        )
        
        # Log the copy operation
        if copied_by:
            await self.activity.log_activity(
                activity_type=ActivityType.SETTINGS_CHANGED,
                title=f"Settings copied from {source_entity_id}",
                description=f"Copied settings to {target_entity_id} at {level.value} level",
                tenant_id=target_entity_id if level == SettingsLevel.TENANT else None,
                user_id=copied_by,
                metadata={
                    "action": "copy",
                    "source": str(source_entity_id),
                    "target": str(target_entity_id),
                    "level": level.value,
                    "categories": [c.value for c in (categories or [])]
                }
            )
        
        return result
    
    async def export_settings(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        format: str = "json",
        include_defaults: bool = False
    ) -> str:
        """Export settings for backup or migration"""
        data = await self.repository.export_settings(level, entity_id, format)
        
        if not include_defaults:
            # Remove default values to reduce export size
            exported = json.loads(data)
            for category in exported:
                if category in Settings.DEFAULT_SETTINGS:
                    defaults = Settings.DEFAULT_SETTINGS[SettingsCategory(category)]
                    for key in list(exported[category].keys()):
                        if exported[category][key] == defaults.get(key):
                            del exported[category][key]
            data = json.dumps(exported, indent=2)
        
        return data
    
    async def import_settings(
        self,
        level: SettingsLevel,
        entity_id: UUID,
        data: str,
        format: str = "json",
        merge: bool = True,
        imported_by: UUID = None
    ) -> List[Settings]:
        """Import settings from backup or migration"""
        result = await self.repository.import_settings(
            level=level,
            entity_id=entity_id,
            data=data,
            format=format,
            merge=merge
        )
        
        # Clear caches
        if level == SettingsLevel.USER:
            await self._clear_user_cache(entity_id)
        elif level == SettingsLevel.TENANT:
            await self._clear_tenant_cache(entity_id)
        else:
            await self._clear_all_cache()
        
        # Log import
        if imported_by:
            await self.activity.log_activity(
                activity_type=ActivityType.IMPORT_COMPLETED,
                title=f"Settings imported for {level.value}",
                description=f"Imported {len(result)} settings from {format} format",
                tenant_id=entity_id if level == SettingsLevel.TENANT else None,
                user_id=imported_by,
                metadata={
                    "entity_id": str(entity_id),
                    "level": level.value,
                    "format": format,
                    "merge": merge,
                    "settings_count": len(result)
                }
            )
        
        return result
    
    async def validate_settings(
        self,
        settings: Settings
    ) -> Tuple[bool, List[str]]:
        """Validate settings against business rules"""
        errors = settings.validate()
        
        # Additional validation from repository
        repo_errors = await self.repository.validate_settings(settings)
        errors.extend(repo_errors)
        
        return len(errors) == 0, errors
    
    async def check_compliance(
        self,
        tenant_id: UUID,
        compliance_framework: str
    ) -> Dict[str, Any]:
        """Check if tenant settings meet compliance requirements"""
        return await self.repository.check_compliance(tenant_id, compliance_framework)
    
    async def get_settings_summary(
        self,
        tenant_id: UUID
    ) -> Dict[str, Any]:
        """Get a summary of all settings for a tenant"""
        tenant_settings = await self.repository.get_by_entity(
            level=SettingsLevel.TENANT,
            entity_id=tenant_id
        )
        
        summary = {
            "total_categories": len(SettingsCategory),
            "configured_categories": len(tenant_settings),
            "last_updated": None,
            "compliance_status": {},
            "critical_settings": {},
            "recommendations": []
        }
        
        if tenant_settings:
            # Find most recent update
            latest = max(tenant_settings, key=lambda s: s.updated_at)
            summary["last_updated"] = latest.updated_at.isoformat()
            
            # Check critical settings
            for s in tenant_settings:
                if s.category == SettingsCategory.SECURITY:
                    summary["critical_settings"]["mfa_enabled"] = s.get_value("enforce_mfa", False)
                    summary["critical_settings"]["encryption_enabled"] = s.get_value("data_encryption_at_rest", True)
                elif s.category == SettingsCategory.COMPLIANCE:
                    for framework in ["gdpr", "hipaa", "sox", "pci_dss"]:
                        key = f"{framework}_enabled"
                        if s.get_value(key, False):
                            summary["compliance_status"][framework] = "enabled"
            
            # Generate recommendations
            summary["recommendations"] = await self._generate_recommendations(tenant_settings)
        
        return summary
    
    # Private helper methods
    
    def _validate_security_settings(self, updates: Dict[str, Any]):
        """Validate security-related settings"""
        if "password_min_length" in updates and updates["password_min_length"] < 6:
            raise ValueError("Password minimum length must be at least 6 characters")
        
        if "session_timeout_minutes" in updates and updates["session_timeout_minutes"] < 5:
            raise ValueError("Session timeout must be at least 5 minutes")
        
        if "max_login_attempts" in updates and updates["max_login_attempts"] < 1:
            raise ValueError("Maximum login attempts must be at least 1")
    
    def _validate_compliance_settings(self, updates: Dict[str, Any]):
        """Validate compliance-related settings"""
        # Check for conflicting compliance frameworks
        frameworks = ["gdpr_enabled", "hipaa_enabled", "sox_enabled", "pci_dss_enabled"]
        enabled_count = sum(1 for f in frameworks if updates.get(f, False))
        
        if enabled_count > 2:
            logger.warning("Multiple compliance frameworks enabled - ensure compatibility")
        
        # Validate data residency
        if "data_residency" in updates:
            valid_regions = ["us", "eu", "uk", "ca", "au", "jp", "sg"]
            if updates["data_residency"] not in valid_regions:
                raise ValueError(f"Invalid data residency region. Must be one of: {valid_regions}")
    
    async def _generate_recommendations(self, settings: List[Settings]) -> List[str]:
        """Generate settings recommendations based on current configuration"""
        recommendations = []
        
        for s in settings:
            if s.category == SettingsCategory.SECURITY:
                if not s.get_value("enforce_mfa", False):
                    recommendations.append("Enable Multi-Factor Authentication for enhanced security")
                if s.get_value("password_expiry_days", 90) > 180:
                    recommendations.append("Consider reducing password expiry period to 180 days or less")
            
            elif s.category == SettingsCategory.PERFORMANCE:
                if s.get_value("query_timeout_seconds", 300) > 600:
                    recommendations.append("High query timeout detected - consider optimizing slow queries")
                if not s.get_value("enable_query_optimization", True):
                    recommendations.append("Enable query optimization for better performance")
            
            elif s.category == SettingsCategory.CACHING:
                if not s.get_value("cache_enabled", True):
                    recommendations.append("Enable caching to improve response times")
        
        return recommendations[:5]  # Return top 5 recommendations
    
    async def _notify_critical_changes(
        self,
        tenant_id: UUID,
        category: SettingsCategory,
        changes: Dict[str, Any]
    ):
        """Send notifications for critical setting changes"""
        # This would integrate with your notification service
        critical_keys = {
            SettingsCategory.SECURITY: ["enforce_mfa", "password_expiry_days", "audit_log_retention_days"],
            SettingsCategory.COMPLIANCE: ["gdpr_enabled", "hipaa_enabled", "data_residency"],
        }
        
        if category in critical_keys:
            critical_changes = {k: v for k, v in changes.items() if k in critical_keys[category]}
            if critical_changes:
                logger.info(f"Critical settings changed for tenant {tenant_id}: {critical_changes}")
                # Send actual notifications here
    
    async def _clear_user_cache(self, user_id: UUID):
        """Clear cache for a specific user"""
        pattern = f"{self.CACHE_PREFIX}:user:{user_id}:*"
        await self.cache.delete_pattern(pattern)
    
    async def _clear_tenant_cache(self, tenant_id: UUID):
        """Clear cache for all users in a tenant"""
        # This would need to track user-tenant mappings
        pattern = f"{self.CACHE_PREFIX}:*"
        await self.cache.delete_pattern(pattern)
    
    async def _clear_all_cache(self):
        """Clear all settings cache"""
        pattern = f"{self.CACHE_PREFIX}:*"
        await self.cache.delete_pattern(pattern)