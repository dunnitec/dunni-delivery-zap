"""regras das taxas de entrega: mínimo por bairro, entrega grátis e bairro fora da lista

Revision ID: e5c3b7a9d148
Revises: d2a6f8c1e374
Create Date: 2026-12-07 10:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'e5c3b7a9d148'
down_revision = 'd2a6f8c1e374'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('neighborhoods', schema=None) as batch_op:
        batch_op.add_column(sa.Column('min_order', sa.Numeric(precision=8, scale=2), nullable=True))
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('free_delivery_from', sa.Numeric(precision=8, scale=2), nullable=True))
        batch_op.add_column(sa.Column('deliver_outside', sa.Boolean(), nullable=False, server_default=sa.true()))


def downgrade():
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.drop_column('deliver_outside')
        batch_op.drop_column('free_delivery_from')
    with op.batch_alter_table('neighborhoods', schema=None) as batch_op:
        batch_op.drop_column('min_order')
