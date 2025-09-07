-- Add versioning and backup tables for AI Learning System
-- These tables track versions, backups, and migrations of learning data

-- Learning data versions table
CREATE TABLE IF NOT EXISTS learning_versions (
    version_id VARCHAR(64) PRIMARY KEY,
    tenant_id UUID NOT NULL,
    version_number INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT,
    data_hash VARCHAR(64) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    parent_version VARCHAR(64),
    metadata JSONB,
    
    -- Data snapshots
    patterns_snapshot JSONB,
    rules_snapshot JSONB,
    feedback_snapshot JSONB,
    metrics_snapshot JSONB,
    
    UNIQUE(tenant_id, version_number),
    FOREIGN KEY (parent_version) REFERENCES learning_versions(version_id)
);

-- Backup registry table
CREATE TABLE IF NOT EXISTS learning_backups (
    backup_id VARCHAR(64) PRIMARY KEY,
    tenant_id UUID NOT NULL,
    version_id VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    size_bytes BIGINT,
    compressed BOOLEAN DEFAULT TRUE,
    storage_path TEXT NOT NULL,
    retention_days INTEGER DEFAULT 30,
    expires_at TIMESTAMP,
    metadata JSONB,
    status VARCHAR(20) DEFAULT 'completed',
    
    FOREIGN KEY (version_id) REFERENCES learning_versions(version_id)
);

-- Version migration history
CREATE TABLE IF NOT EXISTS learning_migrations (
    migration_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    from_version VARCHAR(64),
    to_version VARCHAR(64) NOT NULL,
    migration_type VARCHAR(50),
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    changes_applied JSONB,
    
    FOREIGN KEY (from_version) REFERENCES learning_versions(version_id),
    FOREIGN KEY (to_version) REFERENCES learning_versions(version_id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_versions_tenant 
ON learning_versions(tenant_id, version_number DESC);

CREATE INDEX IF NOT EXISTS idx_versions_active 
ON learning_versions(tenant_id, is_active) 
WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_backups_tenant 
ON learning_backups(tenant_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_backups_expires 
ON learning_backups(expires_at) 
WHERE expires_at IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_migrations_tenant
ON learning_migrations(tenant_id, started_at DESC);

-- Grant permissions
GRANT ALL PRIVILEGES ON learning_versions TO ai_learn;
GRANT ALL PRIVILEGES ON learning_backups TO ai_learn;
GRANT ALL PRIVILEGES ON learning_migrations TO ai_learn;