"""Make tenant_id nullable for super_admin users

Revision ID: make_tenant_nullable
Revises: 
Create Date: 2025-08-25 04:40:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'make_tenant_nullable'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Make tenant_id nullable in users table
    op.alter_column('users', 'tenant_id',
                    existing_type=postgresql.UUID(as_uuid=True),
                    nullable=True)
    
    # Add a check constraint to ensure only super_admin can have null tenant_id
    op.execute("""
        ALTER TABLE users ADD CONSTRAINT check_super_admin_tenant
        CHECK (
            (role = 'super_admin' AND tenant_id IS NULL) OR
            (role != 'super_admin' AND tenant_id IS NOT NULL) OR
            (role = 'super_admin' AND tenant_id IS NOT NULL)
        )
    """)


def downgrade():
    # Remove the check constraint
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS check_super_admin_tenant")
    
    # Make tenant_id not nullable again (this might fail if there are super_admins without tenant_id)
    op.alter_column('users', 'tenant_id',
                    existing_type=postgresql.UUID(as_uuid=True),
                    nullable=False)