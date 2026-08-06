"""widen guideline_embeddings to voyage 1024 dim

Revision ID: 733a04b50b34
Revises: 7abcf49a4858
Create Date: 2026-08-06 14:22:39.793094

"""
from collections.abc import Sequence

from pgvector.sqlalchemy import Vector

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '733a04b50b34'
down_revision: str | Sequence[str] | None = '7abcf49a4858'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Existing rows hold 384-dim local-model vectors, which cannot be
    # reinterpreted as 1024-dim data. They're being replaced by a re-embed
    # with Voyage after this migration runs, not migrated in place.
    op.execute('DELETE FROM guideline_embeddings')
    op.alter_column(
        'guideline_embeddings', 'embedding',
        existing_type=Vector(dim=384),
        type_=Vector(dim=1024),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        'guideline_embeddings', 'embedding',
        existing_type=Vector(dim=1024),
        type_=Vector(dim=384),
        existing_nullable=False,
    )
