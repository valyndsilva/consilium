"""The budget is enforced inside Postgres, so these tests need a real one.

Set TEST_DATABASE_URL to a server where a database may be created, such as the
Docker Compose one. A new database is created, migrated and dropped again; the
one in the URL is never written to.
"""

import os
import subprocess
import sys
import uuid
from collections.abc import Iterator
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest


@pytest.fixture(scope="session")
def migrated_database() -> Iterator[str]:
    server = os.environ.get("TEST_DATABASE_URL")
    if not server:
        pytest.skip("TEST_DATABASE_URL is not set")
    name = f"consilium_test_{uuid.uuid4().hex[:12]}"
    url = urlunsplit(urlsplit(server)._replace(path=f"/{name}"))
    with psycopg.connect(server, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
        try:
            with psycopg.connect(url, autocommit=True) as connection:
                connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
            subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                check=True, capture_output=True, env={**os.environ, "DATABASE_URL_DIRECT": url},
            )
            yield url
        finally:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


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
