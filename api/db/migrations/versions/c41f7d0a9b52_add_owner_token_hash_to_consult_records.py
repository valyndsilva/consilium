"""add owner_token_hash to consult_records

Nullable and additive, so it can run before the code that writes it is
deployed. Rows created earlier stay NULL: they match no token and are
unreachable through the API.

Revision ID: c41f7d0a9b52
Revises: 2ac24a19297f
Create Date: 2026-12-21 10:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c41f7d0a9b52'
down_revision: str | Sequence[str] | None = '2ac24a19297f'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('consult_records', sa.Column('owner_token_hash', sa.String(), nullable=True))
    op.create_index(
        'ix_consult_records_owner_token_hash', 'consult_records', ['owner_token_hash']
    )


def downgrade() -> None:
    op.drop_index('ix_consult_records_owner_token_hash', table_name='consult_records')
    op.drop_column('consult_records', 'owner_token_hash')
