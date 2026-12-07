"""add updated_at to queries"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime

revision = '95941e83e135'
down_revision = 'ed777442d2dc'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('queries', sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')))
    
    op.execute("UPDATE queries SET updated_at = created_at WHERE updated_at IS NULL")
    
    op.alter_column('queries', 'updated_at', server_default=None)


def downgrade():
    op.drop_column('queries', 'updated_at')