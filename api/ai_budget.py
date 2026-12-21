"""The global limit on AI usage, shared by every visitor, instance and worker.

Every request to an AI provider goes through provider_call(), which reserves
the most the request could cost before it is sent and corrects that to the
real cost afterwards. No reservation, no request. The totals live in Postgres
and the check happens inside one database function, so simultaneous requests
cannot both take the last of the budget. See
docs/decisions/0007-global-ai-usage-budget.md.

Days and months are UTC. Inspect usage with:
uv run python -m api.ai_usage_report
"""

import asyncio
import json
import logging
import os
import uuid
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from api.ai_pricing import NANO_USD_PER_USD, cost_nano_usd
from api.db import engine as db

logger = logging.getLogger(__name__)

DATABASE_TIMEOUT_SECONDS = 8.0

# A token is never shorter than one byte, so the size of the request bounds
# its input tokens. The allowance covers the few the provider adds itself.
PROVIDER_ADDED_TOKENS = 500

# A run is only let in with room to finish it. Otherwise the last run of the
# day would spend money and then stop half way. Three specialists need nine
# calls, but Voyage's free tier refuses most of a burst, and with those retries
# two measured runs averaged 15.
RUN_HEADROOM_CALLS = 20
RUN_HEADROOM_NANO_USD = 30_000_000
REPORT_HEADROOM_NANO_USD = 6_000_000


class BudgetExceeded(Exception):
    """The demo has used its AI allowance for the day or the month."""


class BudgetUnavailable(Exception):
    """Usage cannot be recorded, so no AI request may be sent."""


@dataclass(frozen=True)
class Limits:
    runs_per_day: int
    calls_per_day: int
    nano_usd_per_day: int
    nano_usd_per_month: int
    warning_percent: int


def _setting(name: str, default: str) -> Decimal:
    try:
        value = Decimal(os.environ.get(name) or default)
    except InvalidOperation:
        raise ValueError(f"{name} must be a number") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"{name} must be zero or more")
    return value


def load_limits() -> Limits:
    """Unset means the default limit, never no limit. Zero stops all AI use."""
    return Limits(
        runs_per_day=int(_setting("AI_RUNS_PER_DAY", "20")),
        calls_per_day=int(_setting("AI_CALLS_PER_DAY", "200")),
        nano_usd_per_day=int(_setting("AI_USD_PER_DAY", "0.25") * NANO_USD_PER_USD),
        nano_usd_per_month=int(_setting("AI_USD_PER_MONTH", "3.00") * NANO_USD_PER_USD),
        warning_percent=int(_setting("AI_WARNING_PERCENT", "80")),
    )


def today() -> date:
    return datetime.now(UTC).date()


async def _run_function(statement: str, parameters: Mapping[str, object]) -> Any:
    # Any: a SQLAlchemy Row, whose columns depend on the function called.
    async with (
        asyncio.timeout(DATABASE_TIMEOUT_SECONDS),
        db.shared_engine().connect() as connection,
    ):
        return (await connection.execute(text(statement), parameters)).one()


async def _reserve(
    *,
    add_runs: int = 0,
    need_calls: int,
    need_nano_usd: int,
    call_id: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    purpose: str | None = None,
) -> None:
    limits = load_limits()
    try:
        row = await _run_function(
            "SELECT * FROM ai_budget_reserve(:day, :add_runs, :need_calls, :need_cost,"
            " :max_runs, :max_calls, :max_day_cost, :max_month_cost,"
            " :call_id, :provider, :model, :purpose)",
            {
                "day": today(),
                "add_runs": add_runs,
                "need_calls": need_calls,
                "need_cost": need_nano_usd,
                "max_runs": limits.runs_per_day,
                "max_calls": limits.calls_per_day,
                "max_day_cost": limits.nano_usd_per_day,
                "max_month_cost": limits.nano_usd_per_month,
                "call_id": call_id,
                "provider": provider,
                "model": model,
                "purpose": purpose,
            },
        )
    except (SQLAlchemyError, OSError, TimeoutError) as error:
        # The type only: a driver's message can include connection details.
        logger.error("AI usage could not be reserved: %s", type(error).__name__)
        raise BudgetUnavailable from error

    if row.refused_by is not None:
        logger.warning("AI request refused: the %s limit has been reached", row.refused_by)
        raise BudgetExceeded(row.refused_by)

    added_calls = 0 if call_id is None else 1
    added_cost = 0 if call_id is None else need_nano_usd
    for name, used, added, limit in (
        ("daily run", row.day_runs, add_runs, limits.runs_per_day),
        ("daily call", row.day_calls, added_calls, limits.calls_per_day),
        ("daily spend", row.day_cost, added_cost, limits.nano_usd_per_day),
        ("monthly spend", row.month_cost, added_cost, limits.nano_usd_per_month),
    ):
        for percent in (100, limits.warning_percent):
            if (used - added) * 100 < percent * limit <= used * 100:
                logger.warning("AI usage has reached %d%% of the %s limit", percent, name)
                break


async def start_run() -> None:
    """Counts one consultation against the daily limit."""
    await _reserve(
        add_runs=1, need_calls=RUN_HEADROOM_CALLS, need_nano_usd=RUN_HEADROOM_NANO_USD
    )


async def check_room_for_report() -> None:
    """Reserves nothing. The report's own call does that when it is sent."""
    await _reserve(need_calls=1, need_nano_usd=REPORT_HEADROOM_NANO_USD)


class ProviderCall:
    def __init__(self) -> None:
        self.usage: tuple[int, int] | None = None

    def record_usage(self, input_tokens: int, output_tokens: int) -> None:
        self.usage = (input_tokens, output_tokens)


async def _settle(call_id: str, model: str, outcome: str, call: ProviderCall) -> None:
    input_tokens, output_tokens = call.usage or (None, None)
    try:
        await _run_function(
            "SELECT ai_budget_settle(:call_id, :outcome, :cost, :input_tokens, :output_tokens)",
            {
                "call_id": call_id,
                "outcome": outcome,
                "cost": cost_nano_usd(model, *call.usage) if call.usage else None,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        )
    except (SQLAlchemyError, OSError, TimeoutError) as error:
        # The full reservation stays counted, so nothing is under-recorded and
        # a consultation that has its answer need not fail.
        logger.error("AI usage could not be settled: %s", type(error).__name__)


@asynccontextmanager
async def provider_call(
    provider: str, model: str, purpose: str, payload: dict[str, Any], max_output_tokens: int = 0
) -> AsyncIterator[ProviderCall]:
    """Wraps exactly one HTTP request to a provider; a retry is another call.

    A call that reports its usage is charged for it. One that fails, times out
    or never reports back keeps its full reservation, because the provider may
    have done the work.
    """
    call_id = uuid.uuid4().hex
    input_tokens = len(json.dumps(payload).encode()) + PROVIDER_ADDED_TOKENS
    await _reserve(
        need_calls=1,
        need_nano_usd=cost_nano_usd(model, input_tokens, max_output_tokens),
        call_id=call_id,
        provider=provider,
        model=model,
        purpose=purpose,
    )
    call = ProviderCall()
    outcome = "failed"
    try:
        yield call
    except (TimeoutError, httpx.TimeoutException, asyncio.CancelledError):
        outcome = "timed_out"
        raise
    finally:
        await _settle(call_id, model, "settled" if call.usage else outcome, call)
