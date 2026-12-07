"""remove_refresh_token_from_users_table"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '6fc57f875ea2'
down_revision: Union[str, None] = 'c001da03cd30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='users' 
                AND column_name='refresh_token'
            ) THEN
                ALTER TABLE users DROP COLUMN refresh_token;
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='users' 
                AND column_name='refresh_token_expires_at'
            ) THEN
                ALTER TABLE users DROP COLUMN refresh_token_expires_at;
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$
        BEGIN
            RAISE NOTICE 'Removed refresh token columns from users table - tokens are now managed in Redis';
        END $$;
    """)


def downgrade() -> None:
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='users' 
                AND column_name='refresh_token'
            ) THEN
                ALTER TABLE users ADD COLUMN refresh_token TEXT;
            END IF;
        END $$;
    """)
    
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name='users' 
                AND column_name='refresh_token_expires_at'
            ) THEN
                ALTER TABLE users ADD COLUMN refresh_token_expires_at TIMESTAMP;
            END IF;
        END $$;
    """)
