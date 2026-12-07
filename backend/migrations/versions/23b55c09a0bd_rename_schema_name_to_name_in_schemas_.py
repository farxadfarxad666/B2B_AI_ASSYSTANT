"""rename schema_name to name in schemas table"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '23b55c09a0bd'
down_revision: Union[str, None] = '496a9e56367a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column('schemas', 'schema_name', new_column_name='name')
    
    op.add_column('schemas', sa.Column('scanned_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column('schemas', 'scanned_at')
    
    op.alter_column('schemas', 'name', new_column_name='schema_name')
