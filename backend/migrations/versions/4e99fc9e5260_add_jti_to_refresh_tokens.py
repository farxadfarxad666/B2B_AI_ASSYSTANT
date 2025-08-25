"""add_jti_to_refresh_tokens

Revision ID: 4e99fc9e5260
Revises: 675d89f9a04b
Create Date: 2025-08-10 20:16:36.597283

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4e99fc9e5260'
down_revision: Union[str, None] = '675d89f9a04b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add jti column to refresh_tokens table
    op.add_column('refresh_tokens', sa.Column('jti', sa.String(length=255), nullable=False, server_default=''))
    
    # Create unique index on jti
    op.create_index('ix_refresh_tokens_jti', 'refresh_tokens', ['jti'], unique=True)


def downgrade() -> None:
    # Drop jti column and index
    op.drop_index('ix_refresh_tokens_jti', 'refresh_tokens')
    op.drop_column('refresh_tokens', 'jti')
