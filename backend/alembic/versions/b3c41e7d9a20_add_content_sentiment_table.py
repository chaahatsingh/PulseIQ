"""add content_sentiment table

Revision ID: b3c41e7d9a20
Revises: f8bebdcb6c9c
Create Date: 2026-12-04 11:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b3c41e7d9a20'
down_revision: Union[str, Sequence[str], None] = 'f8bebdcb6c9c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'content_sentiment',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('content_id', sa.Integer(), nullable=False),
        sa.Column('label', sa.String(length=10), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('positive', sa.Float(), nullable=False),
        sa.Column('neutral', sa.Float(), nullable=False),
        sa.Column('negative', sa.Float(), nullable=False),
        sa.Column('model_name', sa.String(length=255), nullable=False),
        sa.Column('analyzed_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['content_id'], ['content.id'],
            name='content_sentiment_content_id_fkey', ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('content_id', name='content_sentiment_content_id_key'),
    )
    op.create_index('ix_content_sentiment_label', 'content_sentiment', ['label'])


def downgrade() -> None:
    op.drop_index('ix_content_sentiment_label', table_name='content_sentiment')
    op.drop_table('content_sentiment')
