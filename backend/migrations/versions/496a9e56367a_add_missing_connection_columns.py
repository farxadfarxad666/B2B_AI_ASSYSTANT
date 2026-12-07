"""add missing connection columns"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '496a9e56367a'
down_revision: Union[str, None] = '7ae5b15c6e46'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('customer_connections', sa.Column('last_scan_at', sa.DateTime(), nullable=True))
    op.add_column('customer_connections', sa.Column('status', sa.String(length=50), nullable=True, server_default='active'))
    op.add_column('customer_connections', sa.Column('error_message', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('customer_connections', 'error_message')
    op.drop_column('customer_connections', 'status')
    op.drop_column('customer_connections', 'last_scan_at')
