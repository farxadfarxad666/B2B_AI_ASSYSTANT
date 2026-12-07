"""set default execution time for existing queries"""
from alembic import op
import sqlalchemy as sa

revision = '96841e84f236'
down_revision = '97a985f216db'
branch_labels = None
depends_on = None


def upgrade():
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
    op.execute("UPDATE queries SET execution_time_ms = NULL WHERE execution_time_ms IN (500.0, 1500.0, 2000.0)")