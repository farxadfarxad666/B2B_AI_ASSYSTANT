"""Make tenant_id nullable for super_admin users"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'make_tenant_nullable'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('users', 'tenant_id',
                    existing_type=postgresql.UUID(as_uuid=True),
                    nullable=True)
    
    op.execute("""
        ALTER TABLE users ADD CONSTRAINT check_super_admin_tenant
        CHECK (
            (role = 'super_admin' AND tenant_id IS NULL) OR
            (role != 'super_admin' AND tenant_id IS NOT NULL) OR
            (role = 'super_admin' AND tenant_id IS NOT NULL)
        )
    """)


def downgrade():
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS check_super_admin_tenant")
    
    op.alter_column('users', 'tenant_id',
                    existing_type=postgresql.UUID(as_uuid=True),
                    nullable=False)