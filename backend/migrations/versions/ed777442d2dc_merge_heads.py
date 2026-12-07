"""merge_heads"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'ed777442d2dc'
down_revision: Union[str, None] = ('23b55c09a0bd', 'make_tenant_nullable')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
