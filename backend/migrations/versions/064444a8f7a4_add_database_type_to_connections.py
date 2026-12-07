"""add database_type to connections"""
from alembic import op
import sqlalchemy as sa


revision = '064444a8f7a4'
down_revision = '4e99fc9e5260'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('customer_connections', sa.Column('database_type', sa.String(length=50), nullable=False, server_default='postgresql'))


def downgrade():
    op.drop_column('customer_connections', 'database_type')