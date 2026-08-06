"""baseline: no application schema yet

Revision ID: 43134a73c925
Revises: 
Create Date: 2026-08-06 13:20:46.457133

"""
from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = '43134a73c925'
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # No application tables exist yet. LangGraph's checkpointer manages its
    # own schema via checkpointer.setup(), not Alembic. This revision exists
    # so migration history starts here, before the first real model.
    pass


def downgrade() -> None:
    pass
