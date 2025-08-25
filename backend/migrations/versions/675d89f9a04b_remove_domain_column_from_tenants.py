"""remove_domain_column_from_tenants

Revision ID: 675d89f9a04b
Revises: 10eb46f97981
Create Date: 2025-08-10 13:53:25.853204

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '675d89f9a04b'
down_revision: Union[str, None] = '10eb46f97981'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Remove the domain column that's not needed for our organization system
    op.drop_constraint('tenants_domain_key', 'tenants', type_='unique')
    op.drop_column('tenants', 'domain')


def downgrade() -> None:
    # Add back the domain column
    op.add_column('tenants', sa.Column('domain', sa.String(length=255), nullable=False, server_default=''))
    op.create_unique_constraint('tenants_domain_key', 'tenants', ['domain'])
