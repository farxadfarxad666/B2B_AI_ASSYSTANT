"""fix_excel_file_data_column_type

Revision ID: 22e7656084eb
Revises: baafa53a958f
Create Date: 2025-09-04 04:26:08.001003

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '22e7656084eb'
down_revision: Union[str, None] = 'baafa53a958f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Change excel_file_data from LargeBinary to Text to match the model
    op.alter_column('database_connections', 'excel_file_data',
                    type_=sa.Text(),
                    existing_type=sa.LargeBinary(),
                    existing_nullable=True)


def downgrade() -> None:
    # Change excel_file_data back to LargeBinary
    op.alter_column('database_connections', 'excel_file_data',
                    type_=sa.LargeBinary(),
                    existing_type=sa.Text(),
                    existing_nullable=True)
