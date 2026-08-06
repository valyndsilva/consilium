"""add guideline_embeddings table

Revision ID: 7abcf49a4858
Revises: 43134a73c925
Create Date: 2026-08-06 14:00:52.719238

"""
from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '7abcf49a4858'
down_revision: str | Sequence[str] | None = '43134a73c925'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'guideline_embeddings',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('specialty', sa.String(), nullable=False),
        sa.Column('topic', sa.String(), nullable=False),
        sa.Column('text', sa.String(), nullable=False),
        sa.Column('source_citation', sa.String(), nullable=False),
        sa.Column('embedding', Vector(dim=384), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('guideline_embeddings')
