-- AI Learning Database Schema with Tenant Isolation
-- This database stores learning patterns, optimizations, and feedback per tenant

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Main tenant-isolated learning tables
-- =====================================

-- Query executions with tenant isolation
CREATE TABLE IF NOT EXISTS query_executions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    query_id TEXT NOT NULL,
    query_text TEXT NOT NULL,
    generated_sql TEXT,
    optimized_sql TEXT,
    context JSONB,
    execution_time FLOAT,
    result_count INTEGER,
    error TEXT,
    user_feedback TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    success BOOLEAN DEFAULT FALSE,
    improvements JSONB,
    confidence_score FLOAT,
    UNIQUE(tenant_id, query_id)
);

-- Query patterns learned per tenant
CREATE TABLE IF NOT EXISTS query_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    pattern_id TEXT NOT NULL,
    pattern_type TEXT,
    pattern_text TEXT,
    success_rate FLOAT,
    avg_execution_time FLOAT,
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP,
    metadata JSONB,
    domain TEXT, -- e-commerce, saas, manufacturing, etc.
    UNIQUE(tenant_id, pattern_id)
);

-- Optimization rules per tenant
CREATE TABLE IF NOT EXISTS optimization_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    rule_id TEXT NOT NULL,
    condition TEXT,
    action TEXT,
    confidence FLOAT,
    success_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    industry_specific BOOLEAN DEFAULT FALSE,
    UNIQUE(tenant_id, rule_id)
);

-- User feedback with tenant context
CREATE TABLE IF NOT EXISTS user_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    query_id TEXT NOT NULL,
    user_id UUID,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    corrected_sql TEXT,
    comment TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE
);

-- Performance metrics per tenant
CREATE TABLE IF NOT EXISTS performance_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    query_id TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    metric_value FLOAT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Domain-specific templates per tenant/industry
CREATE TABLE IF NOT EXISTS domain_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID,  -- NULL for global templates
    industry TEXT NOT NULL,
    template_name TEXT NOT NULL,
    template_pattern TEXT NOT NULL,
    template_sql TEXT NOT NULL,
    variables JSONB,
    usage_count INTEGER DEFAULT 0,
    success_rate FLOAT DEFAULT 0.0,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used TIMESTAMP
);

-- Query cache with tenant isolation
CREATE TABLE IF NOT EXISTS query_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    query_hash TEXT NOT NULL,
    query_text TEXT NOT NULL,
    result_data JSONB,
    result_count INTEGER,
    cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    hit_count INTEGER DEFAULT 0,
    UNIQUE(tenant_id, query_hash)
);

-- Predictive suggestions per tenant
CREATE TABLE IF NOT EXISTS query_suggestions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    context_hash TEXT NOT NULL,
    suggestions JSONB NOT NULL,
    confidence_scores JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    usage_count INTEGER DEFAULT 0,
    UNIQUE(tenant_id, context_hash)
);

-- Cross-database relationships discovered
CREATE TABLE IF NOT EXISTS cross_db_relationships (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    source_db TEXT NOT NULL,
    source_table TEXT NOT NULL,
    source_column TEXT NOT NULL,
    target_db TEXT NOT NULL,
    target_table TEXT NOT NULL,
    target_column TEXT NOT NULL,
    relationship_type TEXT, -- one-to-one, one-to-many, many-to-many
    confidence FLOAT,
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    verified BOOLEAN DEFAULT FALSE
);

-- Query complexity analysis
CREATE TABLE IF NOT EXISTS query_complexity (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    query_id TEXT NOT NULL,
    complexity_score FLOAT NOT NULL,
    join_count INTEGER DEFAULT 0,
    subquery_count INTEGER DEFAULT 0,
    aggregation_count INTEGER DEFAULT 0,
    estimated_cost FLOAT,
    optimization_potential TEXT,
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tenant_id, query_id)
);

-- Error patterns and fixes
CREATE TABLE IF NOT EXISTS error_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID,  -- NULL for global patterns
    error_pattern TEXT NOT NULL,
    error_type TEXT NOT NULL,
    fix_strategy TEXT NOT NULL,
    success_rate FLOAT DEFAULT 0.0,
    usage_count INTEGER DEFAULT 0,
    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create table for dynamic patterns (NO hardcoded templates)
CREATE TABLE IF NOT EXISTS dynamic_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL,
    pattern_hash VARCHAR(64) NOT NULL,
    natural_template TEXT NOT NULL,
    sql_structure TEXT NOT NULL,
    components JSONB NOT NULL,
    score FLOAT NOT NULL DEFAULT 0,
    usage_count INTEGER NOT NULL DEFAULT 0,
    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tenant_id, pattern_hash)
);

-- Create indexes for performance
CREATE INDEX idx_query_executions_tenant ON query_executions(tenant_id);
CREATE INDEX idx_query_executions_timestamp ON query_executions(timestamp DESC);
CREATE INDEX idx_query_executions_success ON query_executions(tenant_id, success);
CREATE INDEX idx_query_patterns_tenant ON query_patterns(tenant_id);
CREATE INDEX idx_query_patterns_usage ON query_patterns(tenant_id, usage_count DESC);
CREATE INDEX idx_optimization_rules_tenant ON optimization_rules(tenant_id);
CREATE INDEX idx_optimization_rules_confidence ON optimization_rules(tenant_id, confidence DESC);
CREATE INDEX idx_user_feedback_tenant ON user_feedback(tenant_id);
CREATE INDEX idx_user_feedback_unprocessed ON user_feedback(tenant_id, processed) WHERE processed = FALSE;
CREATE INDEX idx_query_cache_tenant ON query_cache(tenant_id);
CREATE INDEX idx_query_cache_expires ON query_cache(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX idx_domain_templates_industry ON domain_templates(industry);
CREATE INDEX idx_cross_db_relationships_tenant ON cross_db_relationships(tenant_id);
CREATE INDEX idx_query_complexity_tenant ON query_complexity(tenant_id);
CREATE INDEX idx_dynamic_patterns_tenant_score ON dynamic_patterns(tenant_id, score DESC);
CREATE INDEX idx_dynamic_patterns_usage ON dynamic_patterns(tenant_id, usage_count DESC);
CREATE INDEX idx_dynamic_patterns_hash ON dynamic_patterns(tenant_id, pattern_hash);

-- Create materialized view for tenant statistics
CREATE MATERIALIZED VIEW IF NOT EXISTS tenant_learning_stats AS
SELECT 
    tenant_id,
    COUNT(DISTINCT query_id) as total_queries,
    AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END) * 100 as success_rate,
    AVG(execution_time) as avg_execution_time,
    COUNT(DISTINCT pattern_id) as learned_patterns,
    MAX(timestamp) as last_activity
FROM query_executions qe
LEFT JOIN query_patterns qp USING (tenant_id)
GROUP BY tenant_id;

-- Create refresh function for materialized view
CREATE OR REPLACE FUNCTION refresh_tenant_stats()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY tenant_learning_stats;
END;
$$ LANGUAGE plpgsql;

-- NO HARDCODED TEMPLATES - System learns dynamically from usage

-- Create function to clean old cache entries
CREATE OR REPLACE FUNCTION clean_expired_cache()
RETURNS void AS $$
BEGIN
    DELETE FROM query_cache WHERE expires_at < CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to update last_updated timestamp
CREATE OR REPLACE FUNCTION update_last_updated()
RETURNS TRIGGER AS $$
BEGIN
    NEW.last_updated = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_optimization_rules_timestamp
BEFORE UPDATE ON optimization_rules
FOR EACH ROW
EXECUTE FUNCTION update_last_updated();

-- Grant appropriate permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO ai_learn;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO ai_learn;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO ai_learn;