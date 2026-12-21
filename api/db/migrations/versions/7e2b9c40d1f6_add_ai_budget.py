"""add the ai budget tables and functions

Additive: nothing existing is altered, so this can run before the code that
uses it is deployed. Downgrading drops the recorded usage.

Revision ID: 7e2b9c40d1f6
Revises: c41f7d0a9b52
Create Date: 2026-12-21 17:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '7e2b9c40d1f6'
down_revision: str | Sequence[str] | None = 'c41f7d0a9b52'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Checks every limit and takes the reservation while holding both total rows,
# so a second caller waits and then sees the first one's usage. Always locks
# the day before the month: two callers can never hold one each.
#
# With a call id it reserves need_calls (1) and need_cost. Without one it only
# checks there is that much room, and adds add_runs.
RESERVE = """
CREATE FUNCTION ai_budget_reserve(
    p_day date, p_add_runs integer, p_need_calls integer, p_need_cost bigint,
    p_max_runs integer, p_max_calls integer, p_max_day_cost bigint, p_max_month_cost bigint,
    p_call_id text, p_provider text, p_model text, p_purpose text
) RETURNS TABLE (
    refused_by text, day_runs integer, day_calls integer, day_cost bigint, month_cost bigint
) LANGUAGE plpgsql AS $$
DECLARE
    day_key text := 'day:' || to_char(p_day, 'YYYY-MM-DD');
    month_key text := 'month:' || to_char(p_day, 'YYYY-MM');
    today ai_budget_periods;
    this_month ai_budget_periods;
    add_calls integer := CASE WHEN p_call_id IS NULL THEN 0 ELSE p_need_calls END;
    add_cost bigint := CASE WHEN p_call_id IS NULL THEN 0 ELSE p_need_cost END;
BEGIN
    INSERT INTO ai_budget_periods (period) VALUES (day_key) ON CONFLICT DO NOTHING;
    SELECT * INTO STRICT today FROM ai_budget_periods WHERE period = day_key FOR UPDATE;
    INSERT INTO ai_budget_periods (period) VALUES (month_key) ON CONFLICT DO NOTHING;
    SELECT * INTO STRICT this_month FROM ai_budget_periods WHERE period = month_key FOR UPDATE;

    refused_by := CASE
        WHEN p_add_runs > 0 AND today.runs + p_add_runs > p_max_runs THEN 'daily run'
        WHEN today.calls + p_need_calls > p_max_calls THEN 'daily call'
        WHEN today.cost_nano_usd + p_need_cost > p_max_day_cost THEN 'daily spend'
        WHEN this_month.cost_nano_usd + p_need_cost > p_max_month_cost THEN 'monthly spend'
    END;

    IF refused_by IS NULL THEN
        UPDATE ai_budget_periods SET
            runs = runs + p_add_runs,
            calls = calls + add_calls,
            cost_nano_usd = cost_nano_usd + add_cost
        WHERE period IN (day_key, month_key);
        IF p_call_id IS NOT NULL THEN
            INSERT INTO ai_call_entries
                (call_id, phase, provider, model, purpose, usage_day, cost_nano_usd)
            VALUES
                (p_call_id, 'reserved', p_provider, p_model, p_purpose, p_day, p_need_cost);
        END IF;
        today.runs := today.runs + p_add_runs;
        today.calls := today.calls + add_calls;
        today.cost_nano_usd := today.cost_nano_usd + add_cost;
        this_month.cost_nano_usd := this_month.cost_nano_usd + add_cost;
    END IF;

    day_runs := today.runs;
    day_calls := today.calls;
    day_cost := today.cost_nano_usd;
    month_cost := this_month.cost_nano_usd;
    RETURN NEXT;
END $$
"""

# Charges the day and month the call was reserved in, even after midnight. A
# null cost keeps the full reservation. The primary key makes a second
# settlement of the same call do nothing.
SETTLE = """
CREATE FUNCTION ai_budget_settle(
    p_call_id text, p_outcome text, p_cost bigint, p_input_tokens integer, p_output_tokens integer
) RETURNS boolean LANGUAGE plpgsql AS $$
DECLARE
    reserved ai_call_entries;
    correction bigint;
BEGIN
    SELECT * INTO STRICT reserved FROM ai_call_entries
        WHERE call_id = p_call_id AND phase = 'reserved';
    correction := coalesce(p_cost, reserved.cost_nano_usd) - reserved.cost_nano_usd;

    INSERT INTO ai_call_entries
        (call_id, phase, outcome, provider, model, purpose, usage_day,
         cost_nano_usd, input_tokens, output_tokens)
    VALUES
        (p_call_id, 'outcome', p_outcome, reserved.provider, reserved.model, reserved.purpose,
         reserved.usage_day, correction, p_input_tokens, p_output_tokens)
    ON CONFLICT DO NOTHING;
    IF NOT FOUND THEN
        RETURN false;
    END IF;

    UPDATE ai_budget_periods SET cost_nano_usd = cost_nano_usd + correction
        WHERE period = 'day:' || to_char(reserved.usage_day, 'YYYY-MM-DD');
    UPDATE ai_budget_periods SET cost_nano_usd = cost_nano_usd + correction
        WHERE period = 'month:' || to_char(reserved.usage_day, 'YYYY-MM');
    RETURN true;
END $$
"""


def upgrade() -> None:
    op.create_table(
        'ai_budget_periods',
        sa.Column('period', sa.String(), nullable=False),
        sa.Column('runs', sa.Integer(), server_default='0', nullable=False),
        sa.Column('calls', sa.Integer(), server_default='0', nullable=False),
        sa.Column('cost_nano_usd', sa.BigInteger(), server_default='0', nullable=False),
        sa.PrimaryKeyConstraint('period'),
    )
    op.create_table(
        'ai_call_entries',
        sa.Column('call_id', sa.String(), nullable=False),
        sa.Column('phase', sa.String(), nullable=False),
        sa.Column('outcome', sa.String(), nullable=True),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('model', sa.String(), nullable=False),
        sa.Column('purpose', sa.String(), nullable=False),
        sa.Column('usage_day', sa.Date(), nullable=False),
        sa.Column('cost_nano_usd', sa.BigInteger(), nullable=False),
        sa.Column('input_tokens', sa.Integer(), nullable=True),
        sa.Column('output_tokens', sa.Integer(), nullable=True),
        sa.Column(
            'created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('call_id', 'phase'),
    )
    op.create_index('ix_ai_call_entries_usage_day', 'ai_call_entries', ['usage_day'])
    # With no policies, only the owner (the role the app connects as) gets in.
    # If Supabase's Data API is ever switched on, its roles cannot reach these
    # tables, directly or through the functions, to reset the budget.
    op.execute('ALTER TABLE ai_budget_periods ENABLE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE ai_call_entries ENABLE ROW LEVEL SECURITY')
    op.execute(RESERVE)
    op.execute(SETTLE)


def downgrade() -> None:
    op.execute('DROP FUNCTION ai_budget_settle')
    op.execute('DROP FUNCTION ai_budget_reserve')
    op.drop_table('ai_call_entries')
    op.drop_table('ai_budget_periods')
