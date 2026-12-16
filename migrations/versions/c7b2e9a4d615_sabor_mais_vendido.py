"""sabor marcado como mais vendido

Revision ID: c7b2e9a4d615
Revises: a8d4c6e0f3b5
Create Date: 2026-11-17 09:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'c7b2e9a4d615'
down_revision = 'a8d4c6e0f3b5'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('products', schema=None) as batch_op:
        batch_op.add_column(sa.Column('featured', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    with op.batch_alter_table('products', schema=None) as batch_op:
        batch_op.drop_column('featured')
