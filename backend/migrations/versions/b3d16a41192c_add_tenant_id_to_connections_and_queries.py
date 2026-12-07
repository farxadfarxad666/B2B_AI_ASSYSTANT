"""add_tenant_id_to_connections_and_queries"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b3d16a41192c'
down_revision: Union[str, None] = 'ed777442d2dc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='tenant_id'
            ) THEN
                ALTER TABLE database_connections ADD COLUMN tenant_id UUID;
                
                -- Add foreign key constraint
                ALTER TABLE database_connections 
                ADD CONSTRAINT database_connections_tenant_id_fkey 
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE;
                
                -- Create index for performance
                CREATE INDEX idx_database_connections_tenant_id ON database_connections(tenant_id);
                
                -- Update existing connections to have tenant_id from their user
                UPDATE database_connections dc
                SET tenant_id = u.tenant_id
                FROM users u
                WHERE dc.user_id = u.id;
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='tenant_id'
            ) THEN
                ALTER TABLE queries ADD COLUMN tenant_id UUID;
                
                -- Add foreign key constraint
                ALTER TABLE queries 
                ADD CONSTRAINT queries_tenant_id_fkey 
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE;
                
                -- Create index for performance
                CREATE INDEX idx_queries_tenant_id ON queries(tenant_id);
                
                -- Update existing queries to have tenant_id from their user
                UPDATE queries q
                SET tenant_id = u.tenant_id
                FROM users u
                WHERE q.user_id = u.id;
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='queries' 
                AND column_name='tenant_id'
            ) THEN
                ALTER TABLE queries DROP CONSTRAINT IF EXISTS queries_tenant_id_fkey;
                DROP INDEX IF EXISTS idx_queries_tenant_id;
                ALTER TABLE queries DROP COLUMN tenant_id;
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='database_connections' 
                AND column_name='tenant_id'
            ) THEN
                ALTER TABLE database_connections DROP CONSTRAINT IF EXISTS database_connections_tenant_id_fkey;
                DROP INDEX IF EXISTS idx_database_connections_tenant_id;
                ALTER TABLE database_connections DROP COLUMN tenant_id;
            END IF;
        END $$;
    """)
