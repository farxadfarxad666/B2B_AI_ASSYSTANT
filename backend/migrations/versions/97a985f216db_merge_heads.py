"""merge heads

Revision ID: 97a985f216db
Revises: 95941e83e135, d2bfc96b4475
Create Date: 2025-08-26 06:07:16.238175

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '97a985f216db'
down_revision: Union[str, None] = ('95941e83e135', 'd2bfc96b4475')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
