"""add_tenant_management_fields

Revision ID: 10eb46f97981
Revises: 97e22690abec
Create Date: 2025-08-10 13:36:05.291857

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '10eb46f97981'
down_revision: Union[str, None] = '97e22690abec'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add missing tenant management fields (description already exists from manual creation)
    op.add_column('tenants', sa.Column('plan', sa.String(length=50), nullable=False, server_default='basic'))
    op.add_column('tenants', sa.Column('settings', sa.Text(), nullable=True))
    op.add_column('tenants', sa.Column('created_by', sa.UUID(), nullable=True))
    
    # Add missing user fields
    op.add_column('users', sa.Column('full_name', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('last_login', sa.DateTime(), nullable=True))
    
    # Add missing indexes for performance
    op.create_index('ix_users_tenant_active', 'users', ['tenant_id', 'is_active'])
    op.create_index('ix_users_email_active', 'users', ['email', 'is_active'])
    op.create_index('ix_users_is_active', 'users', ['is_active'])


def downgrade() -> None:
    # Remove the indexes
    op.drop_index('ix_users_is_active', 'users')
    op.drop_index('ix_users_email_active', 'users')
    op.drop_index('ix_users_tenant_active', 'users')
    
    # Remove the user fields
    op.drop_column('users', 'last_login')
    op.drop_column('users', 'full_name')
    
    # Remove the tenant management fields (keep description as it was manually added before)
    op.drop_column('tenants', 'created_by')
    op.drop_column('tenants', 'settings')
    op.drop_column('tenants', 'plan')
