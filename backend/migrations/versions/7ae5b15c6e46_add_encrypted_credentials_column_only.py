"""add encrypted_credentials column only

Revision ID: 7ae5b15c6e46
Revises: e8e128e56e1f
Create Date: 2025-08-11 01:17:47.365799

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7ae5b15c6e46'
down_revision: Union[str, None] = '064444a8f7a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add encrypted_credentials column to customer_connections table
    op.add_column('customer_connections', sa.Column('encrypted_credentials', sa.Text(), nullable=True))


def downgrade() -> None:
    # Remove encrypted_credentials column
    op.drop_column('customer_connections', 'encrypted_credentials')
