"""Prints AI usage against the budget, for whoever runs the deployment. There
is deliberately no HTTP route for it.

Usage: uv run python -m api.ai_usage_report
"""

import asyncio
import logging

from sqlalchemy import text

from api.ai_budget import load_limits, today
from api.ai_pricing import NANO_USD_PER_USD
from api.db import engine as db

logger = logging.getLogger(__name__)

# A request that has reported nothing for this long was cut off by a crash or
# a restart. Its reservation stays counted.
UNSETTLED_AFTER = "5 minutes"


async def usage_report() -> str:
    limits, day = load_limits(), today()
    async with db.shared_engine().connect() as connection:
        async def total(period: str) -> tuple[int, int, int]:
            row = (await connection.execute(
                text("SELECT runs, calls, cost_nano_usd FROM ai_budget_periods WHERE period = :p"),
                {"p": period},
            )).one_or_none()
            return (row.runs, row.calls, row.cost_nano_usd) if row else (0, 0, 0)

        day_runs, day_calls, day_cost = await total(f"day:{day:%Y-%m-%d}")
        _, _, month_cost = await total(f"month:{day:%Y-%m}")
        by_provider = (await connection.execute(text(f"""
            SELECT r.provider, r.model, count(*) AS calls,
                count(*) FILTER (WHERE o.outcome = 'failed') AS failed,
                count(*) FILTER (WHERE o.outcome = 'timed_out') AS timed_out,
                count(*) FILTER (WHERE o.outcome IS NULL
                    AND r.created_at < now() - interval '{UNSETTLED_AFTER}') AS unsettled,
                sum(r.cost_nano_usd + coalesce(o.cost_nano_usd, 0)) AS cost
            FROM ai_call_entries r
            LEFT JOIN ai_call_entries o ON o.call_id = r.call_id AND o.phase = 'outcome'
            WHERE r.phase = 'reserved' AND r.usage_day = :day
            GROUP BY r.provider, r.model ORDER BY r.provider, r.model
        """), {"day": day})).all()
        month_unsettled = (await connection.execute(text(f"""
            SELECT count(*) AS calls, coalesce(sum(cost_nano_usd), 0) AS cost
            FROM ai_call_entries r
            WHERE phase = 'reserved' AND usage_day >= date_trunc('month', CAST(:day AS date))
                AND created_at < now() - interval '{UNSETTLED_AFTER}'
                AND NOT EXISTS (
                    SELECT 1 FROM ai_call_entries o
                    WHERE o.call_id = r.call_id AND o.phase = 'outcome')
        """), {"day": day})).one()

    def usd(nano: int) -> str:
        return f"${nano / NANO_USD_PER_USD:.4f}"

    def money(name: str, used: int, limit: int) -> str:
        return f"{name:<18}{usd(used)} of {usd(limit)}, {usd(max(limit - used, 0))} left"

    def count(name: str, used: int, limit: int) -> str:
        return f"{name:<18}{used} of {limit}, {max(limit - used, 0)} left"

    lines = [
        f"AI usage on {day:%Y-%m-%d} (UTC)",
        count("runs today", day_runs, limits.runs_per_day),
        count("calls today", day_calls, limits.calls_per_day),
        money("spend today", day_cost, limits.nano_usd_per_day),
        money("spend this month", month_cost, limits.nano_usd_per_month),
        "",
        "calls today by provider",
    ]
    lines += [
        f"  {row.provider} {row.model}: {row.calls} calls, {row.failed} failed,"
        f" {row.timed_out} timed out, {row.unsettled} unsettled, {usd(int(row.cost))}"
        for row in by_provider
    ] or ["  none"]
    lines.append(
        f"unsettled this month: {month_unsettled.calls} calls holding {usd(int(month_unsettled.cost))}"
    )
    return "\n".join(lines)


if __name__ == "__main__":
    from dotenv import load_dotenv

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    load_dotenv()
    logger.info(asyncio.run(usage_report()))
