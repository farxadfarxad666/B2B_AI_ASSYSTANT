"""add updated_at to queries

Revision ID: 95941e83e135
Revises: ed777442d2dc
Create Date: 2025-08-26 02:10:00.000000

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '95941e83e135'
down_revision = 'ed777442d2dc'
branch_labels = None
depends_on = None


def upgrade():
    # Add updated_at column to queries table
    op.add_column('queries', sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')))
    
    # Set initial values for existing rows
    op.execute("UPDATE queries SET updated_at = created_at WHERE updated_at IS NULL")
    
    # Remove the server default after updating existing rows
    op.alter_column('queries', 'updated_at', server_default=None)


def downgrade():
    # Remove the updated_at column
    op.drop_column('queries', 'updated_at')