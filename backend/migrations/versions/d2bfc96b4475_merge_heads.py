"""Merge heads

Revision ID: d2bfc96b4475
Revises: add_dashboard_models, create_schema_tables
Create Date: 2025-08-26 05:06:58.999698

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd2bfc96b4475'
down_revision: Union[str, None] = ('add_dashboard_models', 'create_schema_tables')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
