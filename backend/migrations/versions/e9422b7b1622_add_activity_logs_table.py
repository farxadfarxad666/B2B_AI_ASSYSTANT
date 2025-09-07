"""add_activity_logs_table

Revision ID: e9422b7b1622
Revises: 
Create Date: 2025-09-06 03:30:26.461834

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e9422b7b1622'
down_revision: Union[str, None] = '22e7656084eb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create the activity_logs table
    op.create_table('activity_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('activity_type', sa.String(50), nullable=False),
        sa.Column('activity_title', sa.String(255), nullable=False),
        sa.Column('activity_description', sa.Text(), nullable=True),
        sa.Column('activity_metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for performance
    op.create_index('idx_activity_logs_tenant_id', 'activity_logs', ['tenant_id'])
    op.create_index('idx_activity_logs_user_id', 'activity_logs', ['user_id'])
    op.create_index('idx_activity_logs_activity_type', 'activity_logs', ['activity_type'])
    op.create_index('idx_activity_logs_created_at', 'activity_logs', ['created_at'])
    op.create_index('idx_activity_logs_tenant_created', 'activity_logs', ['tenant_id', 'created_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_activity_logs_tenant_created', table_name='activity_logs')
    op.drop_index('idx_activity_logs_created_at', table_name='activity_logs')
    op.drop_index('idx_activity_logs_activity_type', table_name='activity_logs')
    op.drop_index('idx_activity_logs_user_id', table_name='activity_logs')
    op.drop_index('idx_activity_logs_tenant_id', table_name='activity_logs')
    
    # Drop table
    op.drop_table('activity_logs')