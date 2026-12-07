"""add encrypted_credentials column only"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7ae5b15c6e46'
down_revision: Union[str, None] = '064444a8f7a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('customer_connections', sa.Column('encrypted_credentials', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('customer_connections', 'encrypted_credentials')
