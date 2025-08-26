"""add_missing_columns_to_connections_and_queries

Revision ID: c001da03cd30
Revises: b3d16a41192c
Create Date: 2025-08-26 03:09:18.960489

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c001da03cd30'
down_revision: Union[str, None] = 'b3d16a41192c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add missing columns to database_connections table
    op.execute("""
        DO $$
        BEGIN
            -- Add database_type column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='database_type'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN database_type VARCHAR(50);
            END IF;
            
            -- Add password column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='password'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN password VARCHAR(255);
                -- Copy encrypted password to password column if needed
                UPDATE database_connections 
                SET password = password_encrypted
                WHERE password IS NULL AND password_encrypted IS NOT NULL;
            END IF;
            
            -- Add schema_name column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='schema_name'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN schema_name VARCHAR(255);
            END IF;
            
            -- Add last_scan_at column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='last_scan_at'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN last_scan_at TIMESTAMP;
            END IF;
            
            -- Add status column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='status'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN status VARCHAR(50) DEFAULT 'active';
            END IF;
            
            -- Add error_message column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='error_message'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN error_message TEXT;
            END IF;
            
            -- Add encrypted_credentials column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='encrypted_credentials'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN encrypted_credentials TEXT;
            END IF;
            
            -- Set default values for database_type based on connection_type
            UPDATE database_connections 
            SET database_type = CASE 
                WHEN connection_type = 'postgresql' THEN 'postgresql'
                WHEN connection_type = 'mysql' THEN 'mysql'
                ELSE 'postgresql'
            END
            WHERE database_type IS NULL;
        END $$;
    """)
    
    # Add missing columns to queries table
    op.execute("""
        DO $$
        BEGIN
            -- Add question column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='question'
            ) THEN
                ALTER TABLE queries ADD COLUMN question TEXT;
                -- Copy query_text to question as default
                UPDATE queries SET question = query_text WHERE question IS NULL;
            END IF;
            
            -- Add generated_sql column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='generated_sql'
            ) THEN
                ALTER TABLE queries ADD COLUMN generated_sql TEXT;
                -- Copy query_text to generated_sql as default
                UPDATE queries SET generated_sql = query_text WHERE generated_sql IS NULL;
            END IF;
            
            -- Add result column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='result'
            ) THEN
                ALTER TABLE queries ADD COLUMN result TEXT;
            END IF;
            
            -- Add result_preview column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='result_preview'
            ) THEN
                ALTER TABLE queries ADD COLUMN result_preview TEXT;
            END IF;
            
            -- Add result_storage_url column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='result_storage_url'
            ) THEN
                ALTER TABLE queries ADD COLUMN result_storage_url VARCHAR(500);
            END IF;
            
            -- Add row_count column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='row_count'
            ) THEN
                ALTER TABLE queries ADD COLUMN row_count INTEGER;
                -- Copy from result_count if available
                UPDATE queries SET row_count = result_count 
                WHERE row_count IS NULL AND result_count IS NOT NULL;
            END IF;
            
            -- Add execution_time column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='execution_time'
            ) THEN
                ALTER TABLE queries ADD COLUMN execution_time FLOAT;
                -- Set from execution_time_ms if available
                UPDATE queries SET execution_time = execution_time_ms::float / 1000 
                WHERE execution_time IS NULL AND execution_time_ms IS NOT NULL;
            END IF;
            
            -- Add llm_tokens_used column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='llm_tokens_used'
            ) THEN
                ALTER TABLE queries ADD COLUMN llm_tokens_used INTEGER;
            END IF;
            
            -- Add llm_cost column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='llm_cost'
            ) THEN
                ALTER TABLE queries ADD COLUMN llm_cost FLOAT;
            END IF;
            
            -- Add cached column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='cached'
            ) THEN
                ALTER TABLE queries ADD COLUMN cached BOOLEAN DEFAULT FALSE;
            END IF;
            
            -- Add completed_at column
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='completed_at'
            ) THEN
                ALTER TABLE queries ADD COLUMN completed_at TIMESTAMP;
            END IF;
        END $$;
    """)


def downgrade() -> None:
    # Remove columns from queries table
    op.execute("""
        DO $$
        BEGIN
            -- Remove columns from queries table
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='question') THEN
                ALTER TABLE queries DROP COLUMN question;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='generated_sql') THEN
                ALTER TABLE queries DROP COLUMN generated_sql;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='result') THEN
                ALTER TABLE queries DROP COLUMN result;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='result_preview') THEN
                ALTER TABLE queries DROP COLUMN result_preview;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='result_storage_url') THEN
                ALTER TABLE queries DROP COLUMN result_storage_url;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='row_count') THEN
                ALTER TABLE queries DROP COLUMN row_count;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='execution_time') THEN
                ALTER TABLE queries DROP COLUMN execution_time;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='llm_tokens_used') THEN
                ALTER TABLE queries DROP COLUMN llm_tokens_used;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='llm_cost') THEN
                ALTER TABLE queries DROP COLUMN llm_cost;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='cached') THEN
                ALTER TABLE queries DROP COLUMN cached;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='queries' AND column_name='completed_at') THEN
                ALTER TABLE queries DROP COLUMN completed_at;
            END IF;
            
            -- Remove columns from database_connections table
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='database_type') THEN
                ALTER TABLE database_connections DROP COLUMN database_type;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='password') THEN
                ALTER TABLE database_connections DROP COLUMN password;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='schema_name') THEN
                ALTER TABLE database_connections DROP COLUMN schema_name;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='last_scan_at') THEN
                ALTER TABLE database_connections DROP COLUMN last_scan_at;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='status') THEN
                ALTER TABLE database_connections DROP COLUMN status;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='error_message') THEN
                ALTER TABLE database_connections DROP COLUMN error_message;
            END IF;
            
            IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='database_connections' AND column_name='encrypted_credentials') THEN
                ALTER TABLE database_connections DROP COLUMN encrypted_credentials;
            END IF;
        END $$;
    """)