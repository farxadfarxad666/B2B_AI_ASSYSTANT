"""merge_heads

Revision ID: ed777442d2dc
Revises: 23b55c09a0bd, make_tenant_nullable
Create Date: 2025-08-26 02:58:18.330713

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ed777442d2dc'
down_revision: Union[str, None] = ('23b55c09a0bd', 'make_tenant_nullable')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
