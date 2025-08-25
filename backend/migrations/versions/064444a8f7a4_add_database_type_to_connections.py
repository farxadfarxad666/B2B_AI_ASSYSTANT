"""add database_type to connections

Revision ID: 064444a8f7a4
Revises: 4e99fc9e5260
Create Date: 2025-08-10 20:48:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '064444a8f7a4'
down_revision = '4e99fc9e5260'
branch_labels = None
depends_on = None


def upgrade():
    # Add database_type column to customer_connections table
    op.add_column('customer_connections', sa.Column('database_type', sa.String(length=50), nullable=False, server_default='postgresql'))


def downgrade():
    # Remove database_type column
    op.drop_column('customer_connections', 'database_type')