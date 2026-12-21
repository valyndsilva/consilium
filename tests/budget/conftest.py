"""The budget is enforced inside Postgres, so these tests need a real one; see
tests/conftest.py."""

import psycopg
import pytest


@pytest.fixture
def database(migrated_database: str, monkeypatch: pytest.MonkeyPatch) -> str:
    with psycopg.connect(migrated_database, autocommit=True) as connection:
        connection.execute("TRUNCATE ai_budget_periods, ai_call_entries, consult_records")
    monkeypatch.setenv("DATABASE_URL_POOLED", migrated_database)
    for name in (
        "AI_RUNS_PER_DAY", "AI_CALLS_PER_DAY", "AI_USD_PER_DAY", "AI_USD_PER_MONTH",
        "AI_WARNING_PERCENT", "RATE_LIMIT_PER_HOUR", "GROQ_CACHE_DIR", "VOYAGE_CACHE_DIR",
        "MAX_LIVE_SPECIALTIES",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    return migrated_database


def totals(url: str) -> dict[str, tuple[int, int, int]]:
    """{period: (runs, calls, cost_nano_usd)}"""
    with psycopg.connect(url) as connection:
        rows = connection.execute("SELECT period, runs, calls, cost_nano_usd FROM ai_budget_periods")
        return {period: (runs, calls, cost) for period, runs, calls, cost in rows}


def entries(url: str) -> list[tuple[str, str | None, int]]:
    """(phase, outcome, cost_nano_usd), oldest first"""
    with psycopg.connect(url) as connection:
        return connection.execute(
            "SELECT phase, outcome, cost_nano_usd FROM ai_call_entries ORDER BY created_at, phase DESC"
        ).fetchall()


def ledger_total(url: str) -> int:
    return sum(cost for _, _, cost in entries(url))
