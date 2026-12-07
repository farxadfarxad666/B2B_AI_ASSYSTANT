"""Merge heads"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd2bfc96b4475'
down_revision: Union[str, None] = ('add_dashboard_models', 'create_schema_tables')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
