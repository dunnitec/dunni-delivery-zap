"""pix automático: cobrança do pedido no Mercado Pago

Revision ID: d2a6f8c1e374
Revises: c7b2e9a4d615
Create Date: 2026-11-17 15:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'd2a6f8c1e374'
down_revision = 'c7b2e9a4d615'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('orders', schema=None) as batch_op:
        batch_op.add_column(sa.Column('pix_charge_id', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('pix_code', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('pix_expires_at', sa.DateTime(), nullable=True))
        batch_op.create_index(batch_op.f('ix_orders_pix_charge_id'), ['pix_charge_id'], unique=False)


def downgrade():
    with op.batch_alter_table('orders', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_orders_pix_charge_id'))
        batch_op.drop_column('pix_expires_at')
        batch_op.drop_column('pix_code')
        batch_op.drop_column('pix_charge_id')
