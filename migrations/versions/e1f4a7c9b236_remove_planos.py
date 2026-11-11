"""remove os planos: toda função fica disponível para todas as lojas

Revision ID: e1f4a7c9b236
Revises: a8d4c6e0f3b5
Create Date: 2026-11-11 10:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'e1f4a7c9b236'
down_revision = 'a8d4c6e0f3b5'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.drop_column('plan')


def downgrade():
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('plan', sa.String(length=20), nullable=False, server_default='completo'))
