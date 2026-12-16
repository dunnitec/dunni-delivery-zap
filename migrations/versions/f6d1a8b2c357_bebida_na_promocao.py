"""bebida na promoção: grátis ou por um valor, a cada item da promoção

Revision ID: f6d1a8b2c357
Revises: e5c3b7a9d148
Create Date: 2026-12-08 10:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'f6d1a8b2c357'
down_revision = 'e5c3b7a9d148'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('promotions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('drink_mode', sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column('drink_ids', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('drink_price', sa.Numeric(precision=10, scale=2), nullable=True))


def downgrade():
    with op.batch_alter_table('promotions', schema=None) as batch_op:
        batch_op.drop_column('drink_price')
        batch_op.drop_column('drink_ids')
        batch_op.drop_column('drink_mode')
