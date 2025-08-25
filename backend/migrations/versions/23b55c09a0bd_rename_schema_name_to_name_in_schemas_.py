"""rename schema_name to name in schemas table

Revision ID: 23b55c09a0bd
Revises: 496a9e56367a
Create Date: 2025-08-11 02:45:16.698482

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '23b55c09a0bd'
down_revision: Union[str, None] = '496a9e56367a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rename schema_name column to name in schemas table
    op.alter_column('schemas', 'schema_name', new_column_name='name')
    
    # Add missing columns that exist in the model but not in the original migration
    op.add_column('schemas', sa.Column('scanned_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    # Remove added columns
    op.drop_column('schemas', 'scanned_at')
    
    # Rename name column back to schema_name
    op.alter_column('schemas', 'name', new_column_name='schema_name')
