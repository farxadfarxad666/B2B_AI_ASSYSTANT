"""
Settings Domain Entity - Comprehensive settings management for B2B AI Assistant
"""

from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Optional, Dict, Any, List
from enum import Enum
import json


class SettingsLevel(str, Enum):
    """Settings hierarchy levels"""
    SYSTEM = "system"          # Global system settings (super admin only)
    TENANT = "tenant"          # Organization-wide settings
    USER = "user"             # Individual user preferences
    CONNECTION = "connection"  # Database connection specific settings


class SettingsCategory(str, Enum):
    """Settings categories for organization"""
    # Core System Settings
    GENERAL = "general"
    SECURITY = "security"
    PERFORMANCE = "performance"
    AI_MODELS = "ai_models"
    
    # Query & Data Settings
    QUERY_EXECUTION = "query_execution"
    DATA_GOVERNANCE = "data_governance"
    CACHING = "caching"
    
    # Integration Settings
    INTEGRATIONS = "integrations"
    NOTIFICATIONS = "notifications"
    WEBHOOKS = "webhooks"
    
    # UI/UX Settings
    APPEARANCE = "appearance"
    DASHBOARDS = "dashboards"
    VISUALIZATIONS = "visualizations"
    
    # Monitoring & Compliance
    MONITORING = "monitoring"
    AUDIT = "audit"
    COMPLIANCE = "compliance"
    
    # Advanced Features
    MACHINE_LEARNING = "machine_learning"
    NATURAL_LANGUAGE = "natural_language"
    FEDERATION = "federation"


class Settings:
    """
    Comprehensive settings entity that handles all configuration aspects
    of the B2B AI Assistant system
    """
    
    # Default settings structure with all categories
    DEFAULT_SETTINGS = {
        SettingsCategory.GENERAL: {
            "organization_name": "",
            "timezone": "UTC",
            "date_format": "YYYY-MM-DD",
            "time_format": "24h",
            "language": "en",
            "currency": "USD",
            "fiscal_year_start": "01-01",
            "week_start": "monday",
            "number_format": "1,234.56",
            "default_page_size": 50,
            "max_export_rows": 100000,
            "session_timeout_minutes": 30,
            "api_rate_limit": 1000,
            "enable_telemetry": True,
            "maintenance_mode": False,
            "system_announcement": "",
        },
        
        SettingsCategory.SECURITY: {
            "enforce_mfa": False,
            "password_min_length": 8,
            "password_require_uppercase": True,
            "password_require_lowercase": True,
            "password_require_numbers": True,
            "password_require_special": True,
            "password_expiry_days": 90,
            "max_login_attempts": 5,
            "lockout_duration_minutes": 30,
            "session_timeout_minutes": 30,
            "idle_timeout_minutes": 15,
            "ip_whitelist": [],
            "ip_blacklist": [],
            "allowed_domains": [],
            "enforce_ssl": True,
            "audit_log_retention_days": 365,
            "data_encryption_at_rest": True,
            "field_level_encryption": [],
            "api_key_rotation_days": 90,
            "enable_sso": False,
            "sso_provider": "",
            "sso_config": {},
        },
        
        SettingsCategory.PERFORMANCE: {
            "query_timeout_seconds": 300,
            "max_concurrent_queries": 10,
            "query_result_cache_ttl": 3600,
            "schema_cache_ttl": 86400,
            "connection_pool_size": 20,
            "connection_timeout": 30,
            "batch_size": 1000,
            "parallel_execution": True,
            "max_workers": 4,
            "memory_limit_mb": 2048,
            "temp_file_cleanup_hours": 24,
            "enable_query_optimization": True,
            "enable_adaptive_caching": True,
            "enable_predictive_loading": True,
            "cost_based_optimization": True,
            "statistics_update_interval": 3600,
            "index_recommendation": True,
            "auto_vacuum": True,
            "compression_enabled": True,
        },
        
        SettingsCategory.AI_MODELS: {
            "default_llm_provider": "openai",
            "openai_model": "gpt-4-turbo-preview",
            "anthropic_model": "claude-3-opus",
            "temperature": 0.7,
            "max_tokens": 4096,
            "top_p": 0.9,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0,
            "enable_context_learning": True,
            "context_window_size": 10,
            "enable_fine_tuning": False,
            "fine_tuning_dataset": "",
            "embedding_model": "text-embedding-3-large",
            "embedding_dimensions": 1536,
            "similarity_threshold": 0.85,
            "enable_semantic_search": True,
            "enable_rag": True,
            "rag_chunk_size": 1000,
            "rag_overlap": 200,
            "vector_store_provider": "pinecone",
            "reranking_enabled": True,
            "hallucination_detection": True,
            "confidence_threshold": 0.8,
        },
        
        SettingsCategory.QUERY_EXECUTION: {
            "default_limit": 1000,
            "max_limit": 100000,
            "enable_explain_plan": True,
            "auto_optimize_queries": True,
            "use_prepared_statements": True,
            "enable_query_hints": True,
            "materialized_views": True,
            "incremental_refresh": True,
            "query_result_format": "json",
            "null_handling": "explicit",
            "decimal_precision": 4,
            "string_truncation": 255,
            "enable_pivot_tables": True,
            "enable_window_functions": True,
            "enable_cte": True,
            "cross_database_joins": False,
            "federated_queries": True,
            "query_cost_limit": 1000,
            "resource_governor": True,
            "priority_queuing": True,
            "dead_query_timeout": 600,
        },
        
        SettingsCategory.DATA_GOVERNANCE: {
            "data_classification_enabled": True,
            "pii_detection": True,
            "pii_masking": True,
            "data_lineage_tracking": True,
            "column_level_security": True,
            "row_level_security": True,
            "data_retention_days": 730,
            "archive_strategy": "compress",
            "deletion_approval_required": True,
            "change_data_capture": True,
            "audit_data_access": True,
            "sensitive_data_tags": ["pii", "financial", "health"],
            "compliance_frameworks": ["gdpr", "hipaa", "sox"],
            "data_quality_checks": True,
            "anomaly_detection": True,
            "data_profiling": True,
            "metadata_management": True,
            "data_catalog_enabled": True,
            "business_glossary": True,
        },
        
        SettingsCategory.CACHING: {
            "cache_enabled": True,
            "cache_provider": "redis",
            "cache_ttl_seconds": 3600,
            "cache_size_mb": 1024,
            "cache_eviction_policy": "lru",
            "cache_warming": True,
            "cache_invalidation_strategy": "smart",
            "query_result_cache": True,
            "schema_cache": True,
            "metadata_cache": True,
            "user_session_cache": True,
            "api_response_cache": True,
            "distributed_cache": False,
            "cache_compression": True,
            "cache_encryption": False,
            "cache_statistics": True,
            "cache_hit_ratio_target": 0.8,
            "adaptive_caching": True,
            "predictive_caching": True,
        },
        
        SettingsCategory.INTEGRATIONS: {
            "slack_enabled": False,
            "slack_webhook_url": "",
            "slack_channel": "",
            "teams_enabled": False,
            "teams_webhook_url": "",
            "email_enabled": True,
            "smtp_host": "",
            "smtp_port": 587,
            "smtp_user": "",
            "smtp_from": "",
            "smtp_ssl": True,
            "tableau_enabled": False,
            "tableau_server": "",
            "powerbi_enabled": False,
            "powerbi_workspace": "",
            "looker_enabled": False,
            "looker_api_url": "",
            "dbt_enabled": False,
            "dbt_project_path": "",
            "git_integration": False,
            "git_repository": "",
            "jira_integration": False,
            "jira_url": "",
            "api_gateway_enabled": False,
        },
        
        SettingsCategory.NOTIFICATIONS: {
            "email_notifications": True,
            "in_app_notifications": True,
            "push_notifications": False,
            "sms_notifications": False,
            "notification_digest": "daily",
            "query_completion_notify": True,
            "error_notifications": True,
            "threshold_alerts": True,
            "scheduled_report_notify": True,
            "system_update_notify": True,
            "security_alert_notify": True,
            "usage_limit_notify": True,
            "notification_channels": ["email", "in_app"],
            "quiet_hours_enabled": False,
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "08:00",
            "escalation_enabled": False,
            "escalation_levels": [],
        },
        
        SettingsCategory.WEBHOOKS: {
            "webhooks_enabled": False,
            "webhook_endpoints": [],
            "webhook_retry_count": 3,
            "webhook_timeout_seconds": 30,
            "webhook_batch_size": 100,
            "webhook_authentication": "bearer",
            "webhook_signing_secret": "",
            "event_types": [
                "query.executed",
                "query.failed",
                "data.exported",
                "user.login",
                "security.alert",
            ],
            "payload_format": "json",
            "include_metadata": True,
            "compression": False,
            "encryption": True,
        },
        
        SettingsCategory.APPEARANCE: {
            "theme": "light",
            "primary_color": "#6366f1",
            "secondary_color": "#8b5cf6",
            "font_family": "Inter",
            "font_size": "14px",
            "compact_mode": False,
            "sidebar_collapsed": False,
            "show_breadcrumbs": True,
            "show_footer": True,
            "logo_url": "",
            "favicon_url": "",
            "custom_css": "",
            "animation_enabled": True,
            "high_contrast": False,
            "color_blind_mode": False,
            "rtl_support": False,
            "keyboard_shortcuts": True,
            "tooltips_enabled": True,
            "auto_save": True,
            "confirm_navigation": True,
        },
        
        SettingsCategory.DASHBOARDS: {
            "default_dashboard": "",
            "dashboard_refresh_interval": 300,
            "max_widgets_per_dashboard": 20,
            "enable_sharing": True,
            "public_dashboards": False,
            "embedded_dashboards": True,
            "dashboard_templates": True,
            "widget_library": True,
            "custom_widgets": False,
            "real_time_updates": True,
            "dashboard_versioning": True,
            "dashboard_comments": True,
            "dashboard_scheduling": True,
            "export_formats": ["pdf", "png", "csv"],
            "mobile_responsive": True,
            "tv_mode": False,
            "auto_layout": True,
            "grid_size": 12,
        },
        
        SettingsCategory.VISUALIZATIONS: {
            "default_chart_type": "bar",
            "color_palette": "default",
            "enable_3d_charts": False,
            "enable_animations": True,
            "chart_library": "recharts",
            "max_data_points": 10000,
            "aggregation_default": "sum",
            "null_value_handling": "skip",
            "show_data_labels": False,
            "show_legend": True,
            "show_grid": True,
            "show_tooltips": True,
            "interactive_charts": True,
            "chart_export_enabled": True,
            "custom_chart_types": False,
            "ai_chart_suggestions": True,
            "smart_axes": True,
            "automatic_formatting": True,
            "responsive_charts": True,
        },
        
        SettingsCategory.MONITORING: {
            "monitoring_enabled": True,
            "metrics_provider": "prometheus",
            "metrics_interval": 60,
            "health_check_interval": 30,
            "log_level": "info",
            "log_format": "json",
            "log_retention_days": 30,
            "performance_tracking": True,
            "error_tracking": True,
            "user_activity_tracking": True,
            "query_performance_tracking": True,
            "resource_monitoring": True,
            "alerting_enabled": True,
            "alert_rules": [],
            "anomaly_detection": True,
            "predictive_analytics": False,
            "custom_metrics": [],
            "distributed_tracing": True,
            "apm_integration": False,
            "sla_monitoring": True,
        },
        
        SettingsCategory.AUDIT: {
            "audit_enabled": True,
            "audit_level": "detailed",
            "audit_retention_days": 2555,
            "audit_compression": True,
            "audit_encryption": True,
            "track_queries": True,
            "track_schema_changes": True,
            "track_data_changes": True,
            "track_user_actions": True,
            "track_api_calls": True,
            "track_exports": True,
            "track_failed_logins": True,
            "audit_export_enabled": True,
            "audit_search_enabled": True,
            "compliance_reporting": True,
            "forensic_mode": False,
            "immutable_audit_log": True,
            "audit_log_signing": True,
            "external_audit_system": False,
        },
        
        SettingsCategory.COMPLIANCE: {
            "gdpr_enabled": False,
            "hipaa_enabled": False,
            "sox_enabled": False,
            "pci_dss_enabled": False,
            "data_residency": "us",
            "right_to_forget": True,
            "data_portability": True,
            "consent_management": True,
            "privacy_policy_version": "1.0",
            "terms_version": "1.0",
            "cookie_consent": True,
            "data_processing_agreements": True,
            "compliance_reporting": True,
            "compliance_automation": False,
            "risk_assessment": True,
            "compliance_training": False,
            "incident_management": True,
            "breach_notification": True,
        },
        
        SettingsCategory.MACHINE_LEARNING: {
            "ml_enabled": True,
            "auto_ml": True,
            "model_training": True,
            "model_deployment": True,
            "model_monitoring": True,
            "feature_engineering": True,
            "anomaly_detection": True,
            "predictive_analytics": True,
            "recommendation_engine": True,
            "pattern_recognition": True,
            "time_series_forecasting": True,
            "clustering_enabled": True,
            "classification_enabled": True,
            "regression_enabled": True,
            "deep_learning": False,
            "reinforcement_learning": True,
            "model_versioning": True,
            "model_explainability": True,
            "bias_detection": True,
            "drift_detection": True,
        },
        
        SettingsCategory.NATURAL_LANGUAGE: {
            "nlp_enabled": True,
            "supported_languages": ["en", "es", "fr", "de", "zh"],
            "auto_translation": True,
            "query_suggestions": True,
            "smart_autocomplete": True,
            "intent_recognition": True,
            "entity_extraction": True,
            "sentiment_analysis": False,
            "text_summarization": True,
            "question_answering": True,
            "conversational_ai": True,
            "context_awareness": True,
            "multi_turn_conversations": True,
            "disambiguation": True,
            "spell_correction": True,
            "grammar_correction": False,
            "domain_specific_nlp": True,
            "custom_entities": [],
            "nlp_confidence_threshold": 0.7,
        },
        
        SettingsCategory.FEDERATION: {
            "federation_enabled": True,
            "max_federated_sources": 10,
            "cross_database_joins": True,
            "distributed_queries": True,
            "query_routing": True,
            "load_balancing": True,
            "connection_pooling": True,
            "failover_enabled": True,
            "read_replicas": True,
            "write_splitting": False,
            "cache_coordination": True,
            "schema_mapping": True,
            "data_virtualization": True,
            "federated_security": True,
            "cost_based_routing": True,
            "adaptive_query_execution": True,
            "federated_transactions": False,
            "consistency_level": "eventual",
            "partition_pruning": True,
        },
    }
    
    def __init__(
        self,
        level: SettingsLevel,
        entity_id: UUID,  # tenant_id, user_id, or system_id
        category: SettingsCategory,
        settings_data: Dict[str, Any],
        is_active: bool = True,
        is_inherited: bool = True,  # Whether to inherit from higher level
        id: Optional[UUID] = None,
        created_by: Optional[UUID] = None,
        updated_by: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        version: int = 1,
    ):
        self.id = id or uuid4()
        self.level = level
        self.entity_id = entity_id
        self.category = category
        self.settings_data = settings_data
        self.is_active = is_active
        self.is_inherited = is_inherited
        self.created_by = created_by
        self.updated_by = updated_by
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)
        self.version = version
    
    @classmethod
    def create_default(
        cls,
        level: SettingsLevel,
        entity_id: UUID,
        category: SettingsCategory,
        created_by: Optional[UUID] = None
    ) -> 'Settings':
        """Create settings with default values for a category"""
        default_data = cls.DEFAULT_SETTINGS.get(category, {})
        return cls(
            level=level,
            entity_id=entity_id,
            category=category,
            settings_data=default_data.copy(),
            created_by=created_by
        )
    
    def update(self, updates: Dict[str, Any], updated_by: Optional[UUID] = None):
        """Update settings with new values"""
        self.settings_data.update(updates)
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1
        if updated_by:
            self.created_by = updated_by
    
    def get_value(self, key: str, default: Any = None) -> Any:
        """Get a specific setting value"""
        return self.settings_data.get(key, default)
    
    def set_value(self, key: str, value: Any):
        """Set a specific setting value"""
        self.settings_data[key] = value
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1
    
    def reset_to_defaults(self, category: Optional[SettingsCategory] = None):
        """Reset settings to default values"""
        if category:
            self.settings_data = self.DEFAULT_SETTINGS.get(category, {}).copy()
        else:
            self.settings_data = self.DEFAULT_SETTINGS.get(self.category, {}).copy()
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1
    
    def validate(self) -> List[str]:
        """Validate settings against rules"""
        errors = []
        
        # Add validation logic based on category
        if self.category == SettingsCategory.SECURITY:
            if self.get_value("password_min_length", 8) < 6:
                errors.append("Password minimum length must be at least 6")
            if self.get_value("max_login_attempts", 5) < 1:
                errors.append("Max login attempts must be at least 1")
        
        elif self.category == SettingsCategory.PERFORMANCE:
            if self.get_value("query_timeout_seconds", 300) < 1:
                errors.append("Query timeout must be at least 1 second")
            if self.get_value("max_concurrent_queries", 10) < 1:
                errors.append("Max concurrent queries must be at least 1")
        
        return errors
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary"""
        return {
            "id": str(self.id),
            "level": self.level,
            "entity_id": str(self.entity_id),
            "category": self.category,
            "settings_data": self.settings_data,
            "is_active": self.is_active,
            "is_inherited": self.is_inherited,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "version": self.version,
        }
    
    def merge_with_parent(self, parent_settings: 'Settings') -> Dict[str, Any]:
        """Merge current settings with parent level settings"""
        if not self.is_inherited:
            return self.settings_data
        
        merged = parent_settings.settings_data.copy()
        merged.update(self.settings_data)
        return merged


class SettingsHistory:
    """Track settings changes for audit and rollback"""
    
    def __init__(
        self,
        settings_id: UUID,
        old_value: Dict[str, Any],
        new_value: Dict[str, Any],
        changed_by: UUID,
        change_reason: Optional[str] = None,
        changes: Optional[Dict[str, Any]] = None,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
    ):
        self.id = id or uuid4()
        self.settings_id = settings_id
        self.old_value = old_value
        self.new_value = new_value
        self.changed_by = changed_by
        self.change_reason = change_reason
        self.created_at = created_at or datetime.now(timezone.utc)
        # Compute changes if not provided
        if changes is not None:
            self.changes = changes
        else:
            self.changes = self._compute_changes()
    
    def _compute_changes(self) -> Dict[str, Any]:
        """Compute the specific changes made"""
        changes = {}
        for key, new_val in self.new_value.items():
            old_val = self.old_value.get(key)
            if old_val != new_val:
                changes[key] = {
                    "old": old_val,
                    "new": new_val
                }
        return changes
    
    def get_changes(self) -> Dict[str, Any]:
        """Get the specific changes made"""
        return self.changes