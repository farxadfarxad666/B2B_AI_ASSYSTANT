-- Enable Vector Database functionality using JSONB (compatible with standard PostgreSQL)
-- This provides vector database capabilities without requiring pgvector extension

-- Create new unified table for vector-based learning using JSONB for embeddings
CREATE TABLE IF NOT EXISTS vector_query_intelligence (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    
    -- Original data
    query_text TEXT NOT NULL,
    generated_sql TEXT,
    
    -- Vector embeddings stored as JSONB arrays
    query_embedding_json JSONB,
    sql_embedding_json JSONB,
    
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
    
    -- Unique constraint for deduplication
    CONSTRAINT unique_tenant_query_vqi UNIQUE(tenant_id, query_text)
);

-- Create indexes for fast lookup
CREATE INDEX IF NOT EXISTS idx_vqi_tenant ON vector_query_intelligence(tenant_id);
CREATE INDEX IF NOT EXISTS idx_vqi_success ON vector_query_intelligence(success);
CREATE INDEX IF NOT EXISTS idx_vqi_metadata ON vector_query_intelligence USING gin (metadata);
CREATE INDEX IF NOT EXISTS idx_vqi_created ON vector_query_intelligence(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_vqi_accessed ON vector_query_intelligence(last_accessed DESC);

-- Table for schema embeddings (using JSONB)
CREATE TABLE IF NOT EXISTS schema_embeddings_json (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id UUID NOT NULL,
    
    -- Table/Column information
    table_name TEXT NOT NULL,
    column_name TEXT,
    
    -- Embeddings stored as JSONB
    description_embedding_json JSONB,
    
    -- Context for better SQL generation
    context JSONB DEFAULT '{}',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT unique_schema_element_json UNIQUE(connection_id, table_name, column_name)
);

CREATE INDEX IF NOT EXISTS idx_schema_conn ON schema_embeddings_json(connection_id);
CREATE INDEX IF NOT EXISTS idx_schema_table ON schema_embeddings_json(table_name);

-- Modify existing query_patterns table to support embeddings
ALTER TABLE query_patterns 
ADD COLUMN IF NOT EXISTS query_embedding_json JSONB,
ADD COLUMN IF NOT EXISTS result_embedding_json JSONB;

-- Modify tenant_learning_patterns to support embeddings  
ALTER TABLE tenant_learning_patterns
ADD COLUMN IF NOT EXISTS pattern_embedding_json JSONB,
ADD COLUMN IF NOT EXISTS context_embedding_json JSONB;

-- Create function to calculate cosine similarity between JSONB vectors
CREATE OR REPLACE FUNCTION cosine_similarity_jsonb(vec1 JSONB, vec2 JSONB)
RETURNS FLOAT AS $$
DECLARE
    dot_product FLOAT := 0;
    norm1 FLOAT := 0;
    norm2 FLOAT := 0;
    i INT;
    len INT;
BEGIN
    -- Check if both are arrays
    IF jsonb_typeof(vec1) != 'array' OR jsonb_typeof(vec2) != 'array' THEN
        RETURN 0;
    END IF;
    
    len := LEAST(jsonb_array_length(vec1), jsonb_array_length(vec2));
    
    -- Calculate dot product and norms
    FOR i IN 0..len-1 LOOP
        dot_product := dot_product + ((vec1->>i)::FLOAT * (vec2->>i)::FLOAT);
        norm1 := norm1 + ((vec1->>i)::FLOAT * (vec1->>i)::FLOAT);
        norm2 := norm2 + ((vec2->>i)::FLOAT * (vec2->>i)::FLOAT);
    END LOOP;
    
    -- Avoid division by zero
    IF norm1 = 0 OR norm2 = 0 THEN
        RETURN 0;
    END IF;
    
    RETURN dot_product / (SQRT(norm1) * SQRT(norm2));
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Create function to find similar queries
CREATE OR REPLACE FUNCTION find_similar_queries(
    p_tenant_id UUID,
    p_query_embedding JSONB,
    p_threshold FLOAT DEFAULT 0.8,
    p_limit INT DEFAULT 5
)
RETURNS TABLE (
    id UUID,
    query_text TEXT,
    generated_sql TEXT,
    similarity FLOAT,
    metadata JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        vqi.id,
        vqi.query_text,
        vqi.generated_sql,
        cosine_similarity_jsonb(p_query_embedding, vqi.query_embedding_json) as similarity,
        vqi.metadata
    FROM vector_query_intelligence vqi
    WHERE vqi.tenant_id = p_tenant_id
        AND vqi.success = true
        AND vqi.query_embedding_json IS NOT NULL
        AND cosine_similarity_jsonb(p_query_embedding, vqi.query_embedding_json) >= p_threshold
    ORDER BY similarity DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- Create materialized view for frequently accessed patterns
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_popular_query_patterns AS
SELECT 
    tenant_id,
    query_text,
    generated_sql,
    query_embedding_json,
    COUNT(*) as usage_count,
    AVG(execution_time_ms) as avg_execution_time,
    AVG(user_feedback_score) as avg_feedback_score
FROM vector_query_intelligence
WHERE success = true
GROUP BY tenant_id, query_text, generated_sql, query_embedding_json
HAVING COUNT(*) > 2;

-- Create index on materialized view
CREATE INDEX IF NOT EXISTS idx_mv_popular_tenant ON mv_popular_query_patterns(tenant_id);

-- Function to refresh materialized view
CREATE OR REPLACE FUNCTION refresh_popular_patterns()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_popular_query_patterns;
END;
$$ LANGUAGE plpgsql;