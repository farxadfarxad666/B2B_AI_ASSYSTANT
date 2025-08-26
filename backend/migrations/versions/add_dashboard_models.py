"""add dashboard models

Revision ID: add_dashboard_models
Revises: 6fc57f875ea2
Create Date: 2025-08-26 03:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'add_dashboard_models'
down_revision: Union[str, None] = '6fc57f875ea2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create collections table
    op.create_table('collections',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('owner_user_id', sa.UUID(), nullable=False),
        sa.Column('is_personal', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['owner_user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_collections_id'), 'collections', ['id'], unique=False)
    
    # Create dashboards table
    op.create_table('dashboards',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('collection_id', sa.Integer(), nullable=False),
        sa.Column('owner_user_id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['collection_id'], ['collections.id'], ),
        sa.ForeignKeyConstraint(['owner_user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_dashboards_id'), 'dashboards', ['id'], unique=False)
    
    # Create cards table
    op.create_table('cards',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('collection_id', sa.Integer(), nullable=False),
        sa.Column('owner_user_id', sa.UUID(), nullable=False),
        sa.Column('datasource_id', sa.String(length=255), nullable=False),
        sa.Column('sql', sa.Text(), nullable=False),
        sa.Column('params_json', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('viz_spec_json', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('nl_prompt', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['collection_id'], ['collections.id'], ),
        sa.ForeignKeyConstraint(['owner_user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_cards_id'), 'cards', ['id'], unique=False)
    
    # Create dashboard_tiles table
    op.create_table('dashboard_tiles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('dashboard_id', sa.Integer(), nullable=False),
        sa.Column('card_id', sa.Integer(), nullable=False),
        sa.Column('layout_x', sa.Integer(), nullable=False),
        sa.Column('layout_y', sa.Integer(), nullable=False),
        sa.Column('layout_w', sa.Integer(), nullable=False, default=6),
        sa.Column('layout_h', sa.Integer(), nullable=False, default=8),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['dashboard_id'], ['dashboards.id'], ),
        sa.ForeignKeyConstraint(['card_id'], ['cards.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_dashboard_tiles_id'), 'dashboard_tiles', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_dashboard_tiles_id'), table_name='dashboard_tiles')
    op.drop_table('dashboard_tiles')
    op.drop_index(op.f('ix_cards_id'), table_name='cards')
    op.drop_table('cards')
    op.drop_index(op.f('ix_dashboards_id'), table_name='dashboards')
    op.drop_table('dashboards')
    op.drop_index(op.f('ix_collections_id'), table_name='collections')
    op.drop_table('collections')