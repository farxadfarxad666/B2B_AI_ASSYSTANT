"""add_mongodb_support_to_connections"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'baafa53a958f'
down_revision: Union[str, None] = '96841e84f236'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('database_connections', 
        sa.Column('mongodb_connection_string', sa.Text(), nullable=True)
    )
    op.add_column('database_connections', 
        sa.Column('mongodb_auth_database', sa.String(255), nullable=True)
    )
    
    try:
        op.add_column('database_connections', 
            sa.Column('supabase_url', sa.Text(), nullable=True)
        )
        op.add_column('database_connections', 
            sa.Column('supabase_key', sa.Text(), nullable=True)
        )
    except:
        pass
    
    try:
        op.add_column('database_connections', 
            sa.Column('excel_file_path', sa.Text(), nullable=True)
        )
        op.add_column('database_connections', 
            sa.Column('excel_file_data', sa.LargeBinary(), nullable=True)
        )
        op.add_column('database_connections', 
            sa.Column('excel_file_name', sa.String(255), nullable=True)
        )
        op.add_column('database_connections', 
            sa.Column('excel_file_size', sa.Integer(), nullable=True)
        )
    except:
        pass
    
    op.alter_column('database_connections', 'host',
                    existing_type=sa.String(255),
                    nullable=True)
    op.alter_column('database_connections', 'port',
                    existing_type=sa.Integer(),
                    nullable=True)
    op.alter_column('database_connections', 'database_name',
                    existing_type=sa.String(255),
                    nullable=True)
    op.alter_column('database_connections', 'username',
                    existing_type=sa.String(255),
                    nullable=True)
    op.alter_column('database_connections', 'password_encrypted',
                    existing_type=sa.Text(),
                    nullable=True)


def downgrade() -> None:
    op.drop_column('database_connections', 'mongodb_connection_string')
    op.drop_column('database_connections', 'mongodb_auth_database')
    
    
    pass
