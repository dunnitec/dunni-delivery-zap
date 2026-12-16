"""bebida na promoção: só 1 por pedido ou 1 a cada item (drink_each), a partir de N itens (drink_min)

Revision ID: a7e2c9d4b681
Revises: f6d1a8b2c357
Create Date: 2026-12-10 10:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'a7e2c9d4b681'
down_revision = 'f6d1a8b2c357'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('promotions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('drink_each', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column('drink_min', sa.Integer(), nullable=False, server_default='1'))


def downgrade():
    with op.batch_alter_table('promotions', schema=None) as batch_op:
        batch_op.drop_column('drink_min')
        batch_op.drop_column('drink_each')
