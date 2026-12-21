"""Limits, settlement, concurrency and failure of the AI budget itself."""

import asyncio
import logging
import subprocess
import sys
from datetime import date
from pathlib import Path

import httpx
import psycopg
import pytest

from api import ai_budget
from api.ai_budget import (
    BudgetExceeded,
    BudgetUnavailable,
    load_limits,
    provider_call,
    start_run,
)
from api.ai_pricing import cost_nano_usd
from api.ai_usage_report import usage_report
from tests.budget.conftest import entries, ledger_total, totals

DAY = date(2026, 12, 21)
DAY_KEY, MONTH_KEY = "day:2026-12-21", "month:2026-12"
MODEL = "openai/gpt-oss-20b"

# The empty payload {} is 2 bytes, plus the 500-token allowance.
RESERVED = cost_nano_usd(MODEL, 502, 100)


@pytest.fixture(autouse=True)
def fixed_day(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_budget, "today", lambda: DAY)
    monkeypatch.setattr("api.ai_usage_report.today", lambda: DAY)


def call_id_of_first(url: str) -> str:
    with psycopg.connect(url) as connection:
        row = connection.execute("SELECT call_id FROM ai_call_entries").fetchone()
    assert row is not None
    return row[0]


def usd(nano: int) -> str:
    return f"{nano / 1_000_000_000:.9f}"


async def call(usage: tuple[int, int] | None = (10, 5), model: str = MODEL) -> None:
    provider = "voyage" if model.startswith("voyage") else "groq"
    async with provider_call(provider, model, "test", {}, 0 if provider == "voyage" else 100) as c:
        if usage:
            c.record_usage(*usage)


def test_a_call_is_reserved_in_full_then_charged_what_it_used(database: str) -> None:
    async def scenario() -> None:
        async with provider_call("groq", MODEL, "test", {}, 100) as c:
            assert totals(database)[DAY_KEY] == (0, 1, RESERVED)
            c.record_usage(10, 5)

    asyncio.run(scenario())
    used = cost_nano_usd(MODEL, 10, 5)
    assert totals(database) == {DAY_KEY: (0, 1, used), MONTH_KEY: (0, 1, used)}
    assert entries(database) == [
        ("reserved", None, RESERVED), ("outcome", "settled", used - RESERVED),
    ]


def test_the_run_limit_is_exact(database: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_RUNS_PER_DAY", "2")

    async def scenario() -> None:
        await start_run()
        await start_run()
        with pytest.raises(BudgetExceeded, match="daily run"):
            await start_run()
        # A run already under way still gets its calls.
        await call()

    asyncio.run(scenario())
    assert totals(database)[DAY_KEY][0] == 2


def test_the_call_limit_is_exact_and_shared_between_providers(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_CALLS_PER_DAY", "3")

    async def scenario() -> None:
        await call()
        await call((7, 0), model="voyage-4-lite")
        await call()
        with pytest.raises(BudgetExceeded, match="daily call"):
            await call((7, 0), model="voyage-4-lite")

    asyncio.run(scenario())
    cost = 2 * cost_nano_usd(MODEL, 10, 5) + cost_nano_usd("voyage-4-lite", 7, 0)
    assert totals(database)[DAY_KEY] == (0, 3, cost)
    assert len(entries(database)) == 6


@pytest.mark.parametrize(
    ("setting", "name"), [("AI_USD_PER_DAY", "daily spend"), ("AI_USD_PER_MONTH", "monthly spend")]
)
def test_a_spend_limit_is_exact(
    database: str, monkeypatch: pytest.MonkeyPatch, setting: str, name: str
) -> None:
    monkeypatch.setenv(setting, usd(2 * RESERVED - 1))

    async def one_nano_dollar_short() -> None:
        await call(None)
        with pytest.raises(BudgetExceeded, match=name):
            await call(None)

    asyncio.run(one_nano_dollar_short())
    assert totals(database)[DAY_KEY] == (0, 1, RESERVED)
    monkeypatch.setenv(setting, usd(2 * RESERVED))
    asyncio.run(call(None))
    assert totals(database)[DAY_KEY] == (0, 2, 2 * RESERVED)


def test_a_run_is_refused_when_there_is_no_room_to_finish_it(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_CALLS_PER_DAY", str(ai_budget.RUN_HEADROOM_CALLS))

    async def scenario() -> None:
        await start_run()
        await call()
        with pytest.raises(BudgetExceeded, match="daily call"):
            await start_run()

    asyncio.run(scenario())
    assert totals(database)[DAY_KEY][0] == 1


def test_zero_stops_all_ai_use(database: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_USD_PER_DAY", "0")
    with pytest.raises(BudgetExceeded):
        asyncio.run(call())


def test_days_and_months_roll_over(database: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_RUNS_PER_DAY", "1")
    monkeypatch.setenv("AI_USD_PER_MONTH", usd(ai_budget.RUN_HEADROOM_NANO_USD + RESERVED - 1))

    async def on(day: date) -> None:
        monkeypatch.setattr(ai_budget, "today", lambda: day)
        await start_run()

    asyncio.run(on(date(2026, 12, 30)))
    asyncio.run(call(None))
    # A new day has a new run allowance, but the month's spend carries over.
    with pytest.raises(BudgetExceeded, match="monthly spend"):
        asyncio.run(on(date(2026, 12, 31)))
    asyncio.run(on(date(2027, 1, 1)))
    assert totals(database)["month:2026-12"] == (1, 1, RESERVED)
    assert totals(database)["month:2027-01"] == (1, 0, 0)


def test_a_call_that_crosses_midnight_is_charged_to_the_day_it_started(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def scenario() -> None:
        monkeypatch.setattr(ai_budget, "today", lambda: date(2026, 12, 31))
        async with provider_call("groq", MODEL, "test", {}, 100) as c:
            monkeypatch.setattr(ai_budget, "today", lambda: date(2027, 1, 1))
            c.record_usage(10, 5)

    asyncio.run(scenario())
    used = cost_nano_usd(MODEL, 10, 5)
    assert totals(database) == {"day:2026-12-31": (0, 1, used), "month:2026-12": (0, 1, used)}


def test_warnings_are_logged_once_at_80_and_100_percent(
    database: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("AI_CALLS_PER_DAY", "10")

    def warnings_after(calls: int) -> list[str]:
        caplog.clear()

        async def scenario() -> None:
            for _ in range(calls):
                await call()

        asyncio.run(scenario())
        return [r.getMessage() for r in caplog.records if r.name == "api.ai_budget"]

    with caplog.at_level(logging.WARNING):
        assert warnings_after(7) == []
        assert warnings_after(1) == ["AI usage has reached 80% of the daily call limit"]
        assert warnings_after(1) == []
        assert warnings_after(1) == ["AI usage has reached 100% of the daily call limit"]
        with pytest.raises(BudgetExceeded):
            warnings_after(1)
        assert [r.getMessage() for r in caplog.records] == [
            "AI request refused: the daily call limit has been reached"
        ]


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (httpx.ReadTimeout("slow"), "timed_out"),
        (httpx.ConnectError("down"), "failed"),
        (KeyError("usage"), "failed"),
    ],
)
def test_a_call_that_does_not_report_usage_keeps_its_full_reservation(
    database: str, error: Exception, outcome: str
) -> None:
    async def scenario() -> None:
        with pytest.raises(type(error)):
            async with provider_call("groq", MODEL, "test", {}, 100):
                raise error
        # Trying again is a second call, not a reuse of the first.
        await call()

    asyncio.run(scenario())
    assert entries(database)[1] == ("outcome", outcome, 0)
    assert totals(database)[DAY_KEY] == (0, 2, RESERVED + cost_nano_usd(MODEL, 10, 5))


def test_a_cancelled_call_keeps_its_full_reservation(database: str) -> None:
    async def scenario() -> None:
        async def slow() -> None:
            async with provider_call("groq", MODEL, "test", {}, 100):
                await asyncio.sleep(30)

        with pytest.raises(TimeoutError):
            await asyncio.wait_for(slow(), timeout=1.5)

    asyncio.run(scenario())
    assert entries(database) == [("reserved", None, RESERVED), ("outcome", "timed_out", 0)]


def test_concurrent_calls_cannot_take_more_than_the_limit(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_USD_PER_DAY", usd(5 * RESERVED))
    sent = 0

    async def attempt() -> None:
        nonlocal sent
        async with provider_call("groq", MODEL, "test", {}, 100):
            sent += 1

    async def scenario() -> list[None | BaseException]:
        return await asyncio.gather(*(attempt() for _ in range(40)), return_exceptions=True)

    results = asyncio.run(scenario())
    assert sent == results.count(None) == 5
    assert sum(isinstance(r, BudgetExceeded) for r in results) == 35
    assert totals(database)[DAY_KEY] == (0, 5, 5 * RESERVED)


WORKER = """
import asyncio, sys
from datetime import date
from api import ai_budget
ai_budget.today = lambda: date(2026, 12, 21)

async def attempt():
    try:
        await ai_budget.start_run()
        async with ai_budget.provider_call("groq", "openai/gpt-oss-20b", "test", {}, 100) as call:
            call.record_usage(10, 5)
        return 1
    except ai_budget.BudgetExceeded:
        return 0

async def main():
    print(sum(await asyncio.gather(*(attempt() for _ in range(10)))))

asyncio.run(main())
"""


def test_separate_processes_share_one_limit(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_RUNS_PER_DAY", "13")
    workers = [
        subprocess.Popen([sys.executable, "-c", WORKER], stdout=subprocess.PIPE, text=True)
        for _ in range(4)
    ]
    accepted = [int(worker.communicate(timeout=60)[0]) for worker in workers]
    assert sum(accepted) == 13
    assert totals(database)[DAY_KEY] == (13, 13, 13 * cost_nano_usd(MODEL, 10, 5))
    assert ledger_total(database) == totals(database)[MONTH_KEY][2]


CRASH = """
import asyncio, os
from datetime import date
from api import ai_budget
ai_budget.today = lambda: date(2026, 12, 21)

async def main():
    async with ai_budget.provider_call("groq", "openai/gpt-oss-20b", "test", {}, 100):
        os._exit(1)

asyncio.run(main())
"""


def test_a_crash_keeps_the_reservation_and_a_restart_still_sees_it(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    crashed = subprocess.run([sys.executable, "-c", CRASH], timeout=60, check=False)
    assert crashed.returncode == 1
    assert entries(database) == [("reserved", None, RESERVED)]
    monkeypatch.setenv("AI_CALLS_PER_DAY", "1")
    with pytest.raises(BudgetExceeded):
        asyncio.run(call())

    with psycopg.connect(database, autocommit=True) as connection:
        connection.execute("UPDATE ai_call_entries SET created_at = now() - interval '1 hour'")
    report = asyncio.run(usage_report())
    assert "1 calls, 0 failed, 0 timed out, 1 unsettled" in report
    assert "calls today       1 of 1, 0 left" in report


def test_no_call_is_made_when_the_database_is_unavailable(
    database: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("DATABASE_URL_POOLED", "postgresql://user:hunter2@127.0.0.1:1/none")

    async def scenario() -> None:
        async with provider_call("groq", MODEL, "test", {}, 100):
            pytest.fail("the provider was called without a reservation")

    with pytest.raises(BudgetUnavailable):
        asyncio.run(scenario())
    assert "hunter2" not in caplog.text


def test_an_answer_survives_a_failed_settlement(
    database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_function = ai_budget._run_function

    async def broken_settle(statement: str, parameters: dict) -> object:
        if "settle" in statement:
            raise OSError("connection lost")
        return await run_function(statement, parameters)

    monkeypatch.setattr(ai_budget, "_run_function", broken_settle)
    asyncio.run(call())
    assert totals(database)[DAY_KEY] == (0, 1, RESERVED)


def test_settling_twice_charges_once(database: str) -> None:
    asyncio.run(call())
    before = totals(database)
    with psycopg.connect(database, autocommit=True) as connection:
        again = connection.execute(
            "SELECT ai_budget_settle(call_id, 'settled', 0, 0, 0) FROM ai_call_entries"
            " WHERE phase = 'reserved'"
        ).fetchone()
    assert again == (False,)
    assert totals(database) == before


def test_another_database_role_cannot_reach_the_budget(database: str) -> None:
    """Supabase grants its public API roles access to every new table."""
    asyncio.run(call())
    call_id = call_id_of_first(database)
    with psycopg.connect(database) as connection:
        connection.execute("CREATE ROLE budget_outsider")
        connection.execute("GRANT ALL ON ALL TABLES IN SCHEMA public TO budget_outsider")
        connection.execute("SET ROLE budget_outsider")
        assert connection.execute("SELECT count(*) FROM ai_budget_periods").fetchone() == (0,)
        assert connection.execute("DELETE FROM ai_budget_periods").rowcount == 0
        with pytest.raises(psycopg.errors.NoDataFound):
            connection.execute("SELECT ai_budget_settle(%s, 'settled', 0, 0, 0)", [call_id])
        connection.rollback()
    assert totals(database)[DAY_KEY][1] == 1


def test_limits_default_to_on_and_reject_nonsense(monkeypatch: pytest.MonkeyPatch) -> None:
    names = ("AI_RUNS_PER_DAY", "AI_CALLS_PER_DAY", "AI_USD_PER_DAY", "AI_USD_PER_MONTH",
             "AI_WARNING_PERCENT")
    for name in names:
        monkeypatch.setenv(name, "")
    limits = load_limits()
    assert (limits.runs_per_day, limits.calls_per_day) == (20, 200)
    assert (limits.nano_usd_per_day, limits.nano_usd_per_month) == (250_000_000, 3_000_000_000)
    assert limits.warning_percent == 80
    for bad in ("unlimited", "-1", "nan", "inf"):
        monkeypatch.setenv("AI_USD_PER_DAY", bad)
        with pytest.raises(ValueError, match="AI_USD_PER_DAY"):
            load_limits()


def test_only_the_accounted_clients_know_a_provider_address() -> None:
    api = Path(__file__).parents[2] / "api"
    hosts = ("api.groq.com", "api.voyageai.com")
    assert {
        str(path.relative_to(api)) for path in api.rglob("*.py")
        if any(host in path.read_text() for host in hosts)
    } == {"agents/groq.py", "retrieval/search.py"}
