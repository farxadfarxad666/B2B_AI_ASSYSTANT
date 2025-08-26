"""Create schema tables for database introspection

Revision ID: create_schema_tables
Revises: c001da03cd30
Create Date: 2025-08-26 01:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'create_schema_tables'
down_revision: Union[str, None] = 'c001da03cd30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create schemas table
    op.create_table('schemas',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('connection_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('scanned_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['connection_id'], ['database_connections.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create tables table
    op.create_table('tables',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('schema_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('row_count', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('sample_data', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['schema_id'], ['schemas.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create columns table
    op.create_table('columns',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('table_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('data_type', sa.String(length=100), nullable=False),
        sa.Column('is_nullable', sa.Boolean(), nullable=True),
        sa.Column('is_primary_key', sa.Boolean(), nullable=True),
        sa.Column('is_foreign_key', sa.Boolean(), nullable=True),
        sa.Column('pii_tag', sa.String(length=50), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('sample_values', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['table_id'], ['tables.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for better performance
    op.create_index(op.f('ix_schemas_connection_id'), 'schemas', ['connection_id'], unique=False)
    op.create_index(op.f('ix_tables_schema_id'), 'tables', ['schema_id'], unique=False)
    op.create_index(op.f('ix_columns_table_id'), 'columns', ['table_id'], unique=False)


def downgrade() -> None:
    # Drop indexes
    op.drop_index(op.f('ix_columns_table_id'), table_name='columns')
    op.drop_index(op.f('ix_tables_schema_id'), table_name='tables')
    op.drop_index(op.f('ix_schemas_connection_id'), table_name='schemas')
    
    # Drop tables
    op.drop_table('columns')
    op.drop_table('tables')
    op.drop_table('schemas')