-- Enable pgvector extension on the learning database
-- This transforms our PostgreSQL into a vector database

-- Connect to ai-learning-db (port 5434)
CREATE EXTENSION IF NOT EXISTS vector;

-- Modify existing query_patterns table to include embeddings
ALTER TABLE query_patterns 
ADD COLUMN IF NOT EXISTS query_embedding vector(768),
ADD COLUMN IF NOT EXISTS result_embedding vector(768);

-- Create index for fast similarity search
CREATE INDEX IF NOT EXISTS idx_query_embedding 
ON query_patterns 
USING hnsw (query_embedding vector_cosine_ops);

-- Modify tenant_learning_patterns to include embeddings
ALTER TABLE tenant_learning_patterns
ADD COLUMN IF NOT EXISTS pattern_embedding vector(768),
ADD COLUMN IF NOT EXISTS context_embedding vector(768);

-- Create new unified table for vector-based learning
CREATE TABLE IF NOT EXISTS vector_query_intelligence (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    
    -- Original data
    query_text TEXT NOT NULL,
    generated_sql TEXT,
    
    -- Vector embeddings
    query_embedding vector(768) NOT NULL,
    sql_embedding vector(768),
    
    -- Metadata for context
    metadata JSONB DEFAULT '{}',
    
    -- Performance metrics
    execution_time_ms FLOAT,
    success BOOLEAN DEFAULT true,
    user_feedback_score FLOAT,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    access_count INTEGER DEFAULT 1,
    
    -- Indexes for hybrid search
    CONSTRAINT unique_tenant_query UNIQUE(tenant_id, query_text)
);

-- Create indexes for hybrid search (vector + relational)
CREATE INDEX idx_vector_tenant ON vector_query_intelligence(tenant_id);
CREATE INDEX idx_vector_success ON vector_query_intelligence(success);
CREATE INDEX idx_vector_embedding ON vector_query_intelligence 
    USING hnsw (query_embedding vector_cosine_ops);
CREATE INDEX idx_vector_metadata ON vector_query_intelligence 
    USING gin (metadata);

-- Table for schema embeddings (replace complex schema caching)
CREATE TABLE IF NOT EXISTS schema_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id UUID NOT NULL,
    
    -- Table/Column information
    table_name TEXT NOT NULL,
    column_name TEXT,
    
    -- Embeddings for semantic understanding
    description_embedding vector(768),
    
    -- Context for better SQL generation
    context JSONB DEFAULT '{}',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT unique_schema_element UNIQUE(connection_id, table_name, column_name)
);

CREATE INDEX idx_schema_embedding ON schema_embeddings 
    USING hnsw (description_embedding vector_cosine_ops);