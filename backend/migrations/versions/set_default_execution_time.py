"""set default execution time for existing queries

Revision ID: 96841e84f236
Revises: 97a985f216db
Create Date: 2025-08-26 02:15:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '96841e84f236'
down_revision = '97a985f216db'
branch_labels = None
depends_on = None


def upgrade():
    # Set default execution time for existing queries that don't have one
    # Use a reasonable default based on query status
    op.execute("""
        UPDATE queries 
        SET execution_time_ms = 
            CASE 
                WHEN status = 'completed' THEN 1500.0  -- 1.5 seconds for completed queries
                WHEN status = 'failed' THEN 2000.0     -- 2 seconds for failed queries  
                WHEN status = 'running' THEN NULL      -- Keep NULL for running queries
                ELSE 500.0                             -- 0.5 seconds for other statuses
            END
        WHERE execution_time_ms IS NULL
    """)


def downgrade():
    # Reset execution_time_ms to NULL for queries that had default values
    op.execute("UPDATE queries SET execution_time_ms = NULL WHERE execution_time_ms IN (500.0, 1500.0, 2000.0)")