"""atendimento pelo WhatsApp: conversas, mensagens e as opções do robô de cada loja

Revision ID: b3f1c8e2a907
Revises: a7e2c9d4b681
Create Date: 2026-12-16 12:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b3f1c8e2a907'
down_revision = 'a7e2c9d4b681'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('wa_phone_id', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('wa_options', sa.Text(), nullable=True))
        batch_op.create_unique_constraint('uq_tenants_wa_phone_id', ['wa_phone_id'])

    op.create_table(
        'wa_conversations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('wa_id', sa.String(length=40), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=True),
        sa.Column('status', sa.String(length=12), nullable=False, server_default='robo'),
        sa.Column('attention', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('attention_reason', sa.String(length=200), nullable=True),
        sa.Column('attention_at', sa.DateTime(), nullable=True),
        sa.Column('state_json', sa.Text(), nullable=True),
        sa.Column('order_id', sa.Integer(), nullable=True),
        sa.Column('last_in_at', sa.DateTime(), nullable=True),
        sa.Column('last_message_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['order_id'], ['orders.id']),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'wa_id', name='uq_wa_conversation'),
    )
    with op.batch_alter_table('wa_conversations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_wa_conversations_tenant_id'), ['tenant_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_wa_conversations_last_message_at'), ['last_message_at'], unique=False)

    op.create_table(
        'wa_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        sa.Column('direction', sa.String(length=3), nullable=False),
        sa.Column('author', sa.String(length=12), nullable=False),
        sa.Column('kind', sa.String(length=12), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('wa_message_id', sa.String(length=128), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['conversation_id'], ['wa_conversations.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('wa_messages', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_wa_messages_conversation_id'), ['conversation_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_wa_messages_wa_message_id'), ['wa_message_id'], unique=False)


def downgrade():
    with op.batch_alter_table('wa_messages', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_wa_messages_wa_message_id'))
        batch_op.drop_index(batch_op.f('ix_wa_messages_conversation_id'))
    op.drop_table('wa_messages')
    with op.batch_alter_table('wa_conversations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_wa_conversations_last_message_at'))
        batch_op.drop_index(batch_op.f('ix_wa_conversations_tenant_id'))
    op.drop_table('wa_conversations')
    with op.batch_alter_table('tenants', schema=None) as batch_op:
        batch_op.drop_constraint('uq_tenants_wa_phone_id', type_='unique')
        batch_op.drop_column('wa_options')
        batch_op.drop_column('wa_phone_id')
