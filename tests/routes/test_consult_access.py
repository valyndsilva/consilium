"""Access control on the consultation API, over real HTTP, SQL and graph
runs. Only the model calls are replaced, by counters."""

import asyncio
import importlib
import json
import time
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import create_engine, insert, select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from api import ai_budget, main, rate_limit
from api.db import engine as db
from api.db.models import ConsultRecord
from api.graph.graph import build_graph
from api.graph.state import CostEntry, Proposal
from api.routes import consults
from fixtures.patient_a import patient_a

APPROVE = {"approved": True}


@pytest.fixture
def model_calls(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    calls: Counter[str] = Counter()

    def cost(node: str) -> CostEntry:
        return CostEntry(node=node, prompt_tokens=1, completion_tokens=1, cost_usd=0.0)

    async def map_indications(*_: object) -> tuple[list, CostEntry]:
        calls["map"] += 1
        await asyncio.sleep(0.2)
        return [], cost("map_indications")

    async def advocate(*_: object) -> tuple[None, CostEntry]:
        calls["advocate"] += 1
        return None, cost("advocate")

    async def propose(*args: object) -> tuple[Proposal, dict, CostEntry]:
        calls["mediate"] += 1
        proposal = Proposal(id=str(args[5]), changes=[], created_at=datetime.now(UTC))
        return proposal, {}, cost("mediate")

    async def write_report(*_: object) -> tuple[str, CostEntry]:
        calls["report"] += 1
        return "the report", cost("report")

    def node(name: str) -> object:
        return importlib.import_module(f"api.graph.nodes.{name}")

    monkeypatch.setattr(node("map_indications"), "run_indication_mapper", map_indications)
    monkeypatch.setattr(node("advocates"), "specialty_advocate", advocate)
    monkeypatch.setattr(node("mediate"), "propose_regimen", propose)
    monkeypatch.setattr(node("mediate"), "check_coverage_floor", lambda *_: ([], None))
    monkeypatch.setattr(node("report"), "write_report", write_report)
    return calls


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "consults.db"
    sync_engine = create_engine(f"sqlite:///{path}")
    ConsultRecord.__table__.create(sync_engine)  # type: ignore[attr-defined]

    def engine() -> AsyncEngine:
        return create_async_engine(f"sqlite+aiosqlite:///{path}")

    monkeypatch.setattr(db, "pooled_engine", engine)
    return path


@pytest.fixture
def client(
    database: Path, model_calls: Counter[str], monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    monkeypatch.setenv("GROQ_API_KEY", "unused")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.delenv("RATE_LIMIT_PER_HOUR", raising=False)
    rate_limit._requests.clear()

    # The budget needs Postgres; tests/budget covers it there.
    async def allow() -> None:
        pass

    monkeypatch.setattr(ai_budget, "start_run", allow)
    monkeypatch.setattr(ai_budget, "check_room_for_report", allow)
    monkeypatch.setattr(consults, "STREAM_POLL_SECONDS", 0.05)
    app = FastAPI()
    app.include_router(consults.router)
    app.state.graph = build_graph(InMemorySaver())  # type: ignore[arg-type]
    with TestClient(app) as test_client:
        yield test_client


def request_body() -> dict:
    patient, regimen, _ = patient_a()
    return {
        "patient": patient.model_dump(mode="json"),
        "regimen": [drug.model_dump(mode="json") for drug in regimen],
    }


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def start(client: TestClient, token: str | None = None) -> tuple[str, str]:
    response = client.post("/consults", json=request_body(), headers=auth(token) if token else {})
    assert response.status_code == 200
    return response.json()["consult_id"], response.json()["owner_token"]


def events(client: TestClient, consult_id: str, token: str) -> list[dict]:
    response = client.get(f"/consults/{consult_id}/stream", headers=auth(token))
    assert response.status_code == 200
    return [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def status(client: TestClient, consult_id: str, token: str) -> str:
    snapshots = [e for e in events(client, consult_id, token) if e["event"] == "snapshot"]
    return snapshots[-1]["data"]["status"]


def listed(client: TestClient, token: str) -> list[str]:
    return [row["consult_id"] for row in client.get("/consults", headers=auth(token)).json()]


PRIVATE_REQUESTS = [
    ("GET", "/consults/{id}/stream", None),
    ("POST", "/consults/{id}/approve", APPROVE),
    ("POST", "/consults/{id}/approve", {"approved": False}),
    ("POST", "/consults/{id}/revert", None),
    ("DELETE", "/consults/{id}", None),
]


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer "}, {"Authorization": "Bearer"}, {"Authorization": "Basic YTpi"}],
)
def test_requests_without_a_token_are_refused(client: TestClient, headers: dict[str, str]) -> None:
    consult_id, token = start(client)
    assert status(client, consult_id, token) == "awaiting_signoff"
    assert client.get("/consults", headers=headers).status_code == 401
    for method, path, body in PRIVATE_REQUESTS:
        response = client.request(method, path.format(id=consult_id), json=body, headers=headers)
        assert response.status_code == 401, (method, path)
        assert "egfr" not in response.text
    assert status(client, consult_id, token) == "awaiting_signoff"


@pytest.mark.parametrize("method,path,body", PRIVATE_REQUESTS)
def test_another_visitors_token_cannot_reach_a_consultation(
    client: TestClient, method: str, path: str, body: dict | None
) -> None:
    consult_id, token = start(client)
    other_id, other_token = start(client)
    assert other_token != token
    assert status(client, consult_id, token) == "awaiting_signoff"

    refused = client.request(method, path.format(id=consult_id), json=body, headers=auth(other_token))
    missing = client.request(method, path.format(id="consult-0"), json=body, headers=auth(other_token))
    assert refused.status_code == 404
    assert (refused.status_code, refused.json()) == (missing.status_code, missing.json())

    assert status(client, consult_id, token) == "awaiting_signoff"
    assert listed(client, token) == [consult_id]
    assert listed(client, other_token) == [other_id]


@pytest.mark.parametrize("token", ["wrong", "None", "null", "' OR 1=1 --", "x" * 5000])
def test_an_invalid_token_sees_nothing(client: TestClient, token: str) -> None:
    consult_id, _ = start(client)
    assert client.get("/consults", headers=auth(token)).json() == []
    assert client.get(f"/consults/{consult_id}/stream", headers=auth(token)).status_code == 404


def test_records_older_than_owner_tokens_are_unreachable(client: TestClient, database: Path) -> None:
    with create_engine(f"sqlite:///{database}").begin() as conn:
        conn.execute(
            insert(ConsultRecord).values(id="consult-old", status="completed", created_at=datetime.now(UTC))
        )
    for token in ("None", "null", ""):
        assert "consult-old" not in client.get("/consults", headers=auth(token)).text
        assert client.delete("/consults/consult-old", headers=auth(token)).status_code in (401, 404)


def test_the_owner_can_approve_undo_reject_and_delete(client: TestClient) -> None:
    consult_id, token = start(client)
    assert status(client, consult_id, token) == "awaiting_signoff"

    assert client.post(f"/consults/{consult_id}/approve", json=APPROVE, headers=auth(token)).status_code == 200
    assert status(client, consult_id, token) == "completed"
    assert client.post(f"/consults/{consult_id}/revert", headers=auth(token)).status_code == 200
    assert status(client, consult_id, token) == "awaiting_signoff"

    rejected = client.post(f"/consults/{consult_id}/approve", json={"approved": False}, headers=auth(token))
    assert rejected.status_code == 200
    assert status(client, consult_id, token) == "escalated"

    assert client.delete(f"/consults/{consult_id}", headers=auth(token)).status_code == 200
    assert listed(client, token) == []
    assert client.get(f"/consults/{consult_id}/stream", headers=auth(token)).status_code == 404


def test_one_browser_keeps_one_token_and_a_made_up_token_is_replaced(client: TestClient) -> None:
    first, token = start(client)
    second, same_token = start(client, token)
    assert same_token == token
    assert sorted(listed(client, token)) == sorted([first, second])

    third, issued = start(client, "guessable")
    assert issued != "guessable" and len(issued) >= 43
    assert listed(client, "guessable") == []
    assert listed(client, issued) == [third]


def test_only_a_hash_of_the_token_is_stored(client: TestClient, database: Path) -> None:
    _, token = start(client)
    with create_engine(f"sqlite:///{database}").connect() as conn:
        row = conn.execute(select(ConsultRecord)).one()
    assert token not in str(row)
    assert row.owner_token_hash is not None
    assert token not in client.get("/consults", headers=auth(token)).text


def test_open_streams_do_not_repeat_model_calls(client: TestClient, model_calls: Counter[str]) -> None:
    consult_id, token = start(client)
    with ThreadPoolExecutor(5) as pool:
        streams = list(pool.map(lambda _: events(client, consult_id, token), range(5)))
    assert all(stream[-1]["event"] == "complete" for stream in streams)
    assert all(stream[-2]["data"]["status"] == "awaiting_signoff" for stream in streams)
    assert model_calls["map"] == 1
    assert model_calls["mediate"] == 1


def test_a_run_stopped_by_a_restart_still_resumes_once(
    client: TestClient, model_calls: Counter[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    mediate = importlib.import_module("api.graph.nodes.mediate")
    working = mediate.propose_regimen

    async def crash(*_: object) -> None:
        raise RuntimeError("process stopped")

    monkeypatch.setattr(mediate, "propose_regimen", crash)
    consult_id, token = start(client)
    deadline = time.monotonic() + 5
    while consult_id in consults._running and time.monotonic() < deadline:
        time.sleep(0.02)
    monkeypatch.setattr(mediate, "propose_regimen", working)

    with ThreadPoolExecutor(3) as pool:
        streams = list(pool.map(lambda _: events(client, consult_id, token), range(3)))
    assert all(stream[-2]["data"]["status"] == "awaiting_signoff" for stream in streams)
    assert model_calls["map"] == 1
    assert model_calls["mediate"] == 1


def test_a_decision_is_accepted_as_soon_as_the_stream_completes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    save_status = consults._sync_consult_status

    async def slow_save(consult_id: str, new_status: str) -> None:
        await asyncio.sleep(0.4)
        await save_status(consult_id, new_status)

    monkeypatch.setattr(consults, "_sync_consult_status", slow_save)
    consult_id, token = start(client)
    assert status(client, consult_id, token) == "awaiting_signoff"
    assert client.post(f"/consults/{consult_id}/approve", json=APPROVE, headers=auth(token)).status_code == 200
    assert status(client, consult_id, token) == "completed"
    assert client.get("/consults", headers=auth(token)).json()[0]["status"] == "completed"


def test_reopening_a_failed_run_cannot_repeat_paid_calls_past_the_rate_limit(
    client: TestClient, model_calls: Counter[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(*_: object) -> None:
        model_calls["mediate"] += 1
        raise RuntimeError("unusable model output")

    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "2")
    monkeypatch.setattr(
        importlib.import_module("api.graph.nodes.mediate"), "propose_regimen", fail
    )
    consult_id, token = start(client)
    for _ in range(2):
        with pytest.raises(RuntimeError):
            events(client, consult_id, token)
    assert model_calls["mediate"] == 3
    for _ in range(3):
        assert events(client, consult_id, token)[-1]["event"] == "error"
    assert model_calls["mediate"] == 3


def test_a_decision_cannot_be_undone_while_its_report_is_being_written(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def slow_report(*_: object) -> tuple[str, CostEntry]:
        await asyncio.sleep(0.4)
        cost = CostEntry(node="report", prompt_tokens=1, completion_tokens=1, cost_usd=0.0)
        return "the report", cost

    monkeypatch.setattr(
        importlib.import_module("api.graph.nodes.report"), "write_report", slow_report
    )
    consult_id, token = start(client)
    status(client, consult_id, token)
    client.post(f"/consults/{consult_id}/approve", json=APPROVE, headers=auth(token))
    undo = f"/consults/{consult_id}/revert"
    assert client.post(undo, headers=auth(token)).status_code == 409
    assert status(client, consult_id, token) == "completed"
    assert client.post(undo, headers=auth(token)).status_code == 200
    assert status(client, consult_id, token) == "awaiting_signoff"


def test_a_decision_cannot_be_replayed(client: TestClient, model_calls: Counter[str]) -> None:
    consult_id, token = start(client)
    running = client.post(f"/consults/{consult_id}/approve", json=APPROVE, headers=auth(token))
    assert running.status_code == 409
    assert status(client, consult_id, token) == "awaiting_signoff"

    def approve(_: int) -> int:
        return client.post(f"/consults/{consult_id}/approve", json=APPROVE, headers=auth(token)).status_code

    with ThreadPoolExecutor(4) as pool:
        codes = sorted(pool.map(approve, range(4)))
    assert codes == [200, 409, 409, 409]
    assert status(client, consult_id, token) == "completed"
    assert model_calls["report"] == 1


@pytest.mark.parametrize(
    "change",
    [
        {"cost_ceiling": 1_000_000},
        {"cost_ceiling": -1},
        {"regimen": request_body()["regimen"] * 6},
        {"patient": {**request_body()["patient"], "conditions": [{"id": "c", "name": "x" * 40_000, "active": True}]}},
    ],
)
def test_oversized_or_expensive_requests_are_refused(
    client: TestClient, model_calls: Counter[str], change: dict
) -> None:
    assert client.post("/consults", json={**request_body(), **change}).status_code == 422
    assert not model_calls


def test_rate_limit_ignores_an_address_the_caller_wrote(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "2")

    def create(cloudflare_ip: str, forwarded: str) -> int:
        headers = {"CF-Connecting-IP": cloudflare_ip, "X-Forwarded-For": forwarded}
        return client.post("/consults", json=request_body(), headers=headers).status_code

    assert [create("203.0.113.1", f"10.0.0.{i}") for i in range(3)] == [200, 200, 429]
    assert create("203.0.113.2", "10.0.0.0") == 200


def test_undo_and_approve_cannot_loop_past_the_rate_limit(
    client: TestClient, model_calls: Counter[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "2")
    consult_id, token = start(client)
    codes = []
    for _ in range(3):
        status(client, consult_id, token)
        codes.append(client.post(f"/consults/{consult_id}/approve", json=APPROVE, headers=auth(token)).status_code)
        status(client, consult_id, token)
        client.post(f"/consults/{consult_id}/revert", headers=auth(token))
    assert codes == [200, 200, 429]
    assert model_calls["report"] == 2


def test_every_consultation_route_is_covered_by_this_file() -> None:
    """A new route fails here until someone decides who may call it."""
    paths = main.app.openapi()["paths"]
    routes = {(method.upper(), path) for path, methods in paths.items() for method in methods}
    private = {(method, path.replace("{id}", "{consult_id}")) for method, path, _ in PRIVATE_REQUESTS}
    public = {("POST", "/consults"), ("GET", "/health")}
    has_its_own_token = {("POST", "/keep-alive")}
    assert routes - private - public - has_its_own_token == {("GET", "/consults")}


def test_only_known_sites_may_call_the_api_from_a_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    # No lifespan: preflight requests are answered before any database use.
    browser = TestClient(main.app)

    def preflight(origin: str) -> str | None:
        response = browser.options(
            "/consults",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )
        return response.headers.get("access-control-allow-origin") if response.is_success else None

    assert preflight("https://consilium.valynsilva.com") == "https://consilium.valynsilva.com"
    assert preflight("https://example.com") is None
