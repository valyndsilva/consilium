"""The budget across whole consultations: real HTTP, graph, agents, provider
clients and Postgres. Only the network request to a provider is replaced."""

import json
import time
from collections import Counter
from collections.abc import Callable, Iterator

import httpx
import httpx2  # what the test client returns; the app itself uses httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver

from api import ai_budget, rate_limit
from api.agents import groq
from api.graph.graph import build_graph
from api.routes import consults
from fixtures.patient_a import patient_a
from tests.budget.conftest import entries, ledger_total, totals

ANSWERS: dict[str, dict] = {
    "indication_mappings": {"mappings": []},
    "advocate_position": {"rationale": "keep", "objections": []},
    "proposal": {"changes": []},
    "report": {"report": "the report"},
}
USAGE_LIMIT = consults.USAGE_LIMIT


class Provider:
    """Counts what is sent. `before[purpose]` runs as a request arrives, and
    may change the limits, raise, or return a response of its own."""

    def __init__(self) -> None:
        self.sent: Counter[str] = Counter()
        self.before: dict[str, Callable[[], httpx.Response | None]] = {}

    async def post(self, _client: object, url: str, **kwargs: dict) -> httpx.Response:
        body = kwargs["json"]
        embedding = "voyageai" in url
        purpose = "embed" if embedding else body["response_format"]["json_schema"]["name"]
        self.sent[purpose] += 1
        request = httpx.Request("POST", url)
        early = self.before.get(purpose, lambda: None)()
        if early is not None:
            early.request = request
            return early
        if embedding:
            answer: dict = {"data": [{"embedding": [0.1] * 1024}], "usage": {"total_tokens": 9}}
        else:
            assert body["max_completion_tokens"] == groq.MAX_COMPLETION_TOKENS
            answer = {
                "choices": [{"message": {"content": json.dumps(ANSWERS[purpose])}}],
                "usage": {"prompt_tokens": 500, "completion_tokens": 400},
            }
        return httpx.Response(200, json=answer, request=request)


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> Provider:
    fake = Provider()

    async def post(client: httpx.AsyncClient, url: str, **kwargs: dict) -> httpx.Response:
        return await fake.post(client, url, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    monkeypatch.setattr(groq, "BACKOFF_SECONDS", [0.0, 0.0, 0.0])
    return fake


@pytest.fixture
def client(
    database: str, provider: Provider, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    monkeypatch.setenv("GROQ_API_KEY", "unused")
    monkeypatch.setenv("VOYAGE_AI_API_KEY", "unused")
    monkeypatch.setattr(consults, "STREAM_POLL_SECONDS", 0.05)
    rate_limit._requests.clear()
    app = FastAPI()
    app.include_router(consults.router)
    app.state.graph = build_graph(InMemorySaver())  # type: ignore[arg-type]
    with TestClient(app) as test_client:
        yield test_client


class Consult:
    def __init__(self, client: TestClient) -> None:
        patient, regimen, _ = patient_a()
        response = client.post("/consults", json={
            "patient": patient.model_dump(mode="json"),
            "regimen": [drug.model_dump(mode="json") for drug in regimen],
        })
        assert response.status_code == 200, response.text
        self.client = client
        self.path = f"/consults/{response.json()['consult_id']}"
        self.headers = {"Authorization": f"Bearer {response.json()['owner_token']}"}

    def stream(self) -> tuple[dict, dict]:
        """The last snapshot, and the event that ended the stream."""
        text = self.client.get(f"{self.path}/stream", headers=self.headers).text
        events = [
            json.loads(line.removeprefix("data: "))
            for line in text.splitlines() if line.startswith("data: ")
        ]
        return [e for e in events if e["event"] == "snapshot"][-1]["data"], events[-1]

    def decide(self, approved: bool = True) -> httpx2.Response:
        return self.client.post(
            f"{self.path}/approve", json={"approved": approved}, headers=self.headers
        )

    def undo(self) -> httpx2.Response:
        return self.client.post(f"{self.path}/revert", headers=self.headers)

    def delete(self) -> httpx2.Response:
        return self.client.delete(self.path, headers=self.headers)

    def listed_status(self) -> str:
        return self.client.get("/consults", headers=self.headers).json()[0]["status"]


def day_total(url: str) -> tuple[int, int, int]:
    return next(total for period, total in totals(url).items() if period.startswith("day:"))


def assert_every_request_is_accounted_for(url: str, provider: Provider) -> None:
    _, calls, cost = day_total(url)
    assert calls == provider.sent.total()
    assert calls == sum(phase == "reserved" for phase, _, _ in entries(url))
    assert cost == ledger_total(url) > 0


def test_every_request_in_a_consultation_is_accounted_for(
    client: TestClient, database: str, provider: Provider
) -> None:
    consult = Consult(client)
    assert consult.stream()[0]["status"] == "awaiting_signoff"
    assert consult.decide().status_code == 200
    state, last = consult.stream()
    assert (state["status"], state["report"], last["event"]) == ("completed", "the report", "complete")
    assert set(provider.sent) == {"embed", "indication_mappings", "advocate_position", "proposal", "report"}
    assert_every_request_is_accounted_for(database, provider)
    assert day_total(database)[0] == 1
    assert {outcome for phase, outcome, _ in entries(database) if phase == "outcome"} == {"settled"}


def test_undo_and_delete_refund_nothing(
    client: TestClient, database: str, provider: Provider
) -> None:
    consult = Consult(client)
    consult.stream()
    consult.decide()
    consult.stream()
    used = day_total(database)
    assert consult.undo().status_code == 200
    assert day_total(database) == used
    consult.decide()
    consult.stream()
    assert day_total(database)[1] == used[1] + 1
    used = day_total(database)
    assert consult.delete().status_code == 200
    assert day_total(database) == used
    assert_every_request_is_accounted_for(database, provider)


def test_each_retry_is_accounted_for_separately(
    client: TestClient, database: str, provider: Provider
) -> None:
    def busy_twice() -> httpx.Response | None:
        busy = provider.sent["indication_mappings"] <= 2
        return httpx.Response(429, headers={"retry-after": "0"}) if busy else None

    provider.before["indication_mappings"] = busy_twice
    assert Consult(client).stream()[0]["status"] == "awaiting_signoff"
    assert provider.sent["indication_mappings"] == 3
    assert [outcome for _, outcome, _ in entries(database)].count("failed") == 2
    assert_every_request_is_accounted_for(database, provider)


@pytest.mark.parametrize(
    ("setting", "value"),
    [("AI_RUNS_PER_DAY", "0"), ("AI_CALLS_PER_DAY", "0"),
     ("AI_USD_PER_DAY", "0.001"), ("AI_USD_PER_MONTH", "0.001")],
)
def test_a_new_consultation_is_refused_before_anything_happens(
    client: TestClient, provider: Provider, monkeypatch: pytest.MonkeyPatch,
    setting: str, value: str,
) -> None:
    monkeypatch.setenv(setting, value)
    patient, regimen, _ = patient_a()
    response = client.post("/consults", json={
        "patient": patient.model_dump(mode="json"),
        "regimen": [drug.model_dump(mode="json") for drug in regimen],
    })
    assert (response.status_code, response.json()) == (503, {"detail": USAGE_LIMIT})
    assert not provider.sent


@pytest.mark.parametrize("last_call", ["indication_mappings", "advocate_position"])
def test_a_run_that_meets_the_limit_ends_and_cannot_be_resumed(
    client: TestClient, database: str, provider: Provider, monkeypatch: pytest.MonkeyPatch,
    last_call: str,
) -> None:
    provider.before[last_call] = lambda: monkeypatch.setenv("AI_CALLS_PER_DAY", "1")
    consult = Consult(client)
    state, last = consult.stream()
    assert state["status"] == "failed"
    assert (last["event"], last["data"]) == ("error", USAGE_LIMIT)
    assert consult.listed_status() == "failed"

    sent = provider.sent.total()
    monkeypatch.setenv("AI_CALLS_PER_DAY", "200")
    for _ in range(4):
        assert consult.stream()[1]["data"] == USAGE_LIMIT
    assert provider.sent.total() == sent
    assert consult.undo().status_code == 409
    assert consult.delete().status_code == 200
    assert_every_request_is_accounted_for(database, provider)


def test_a_refused_approval_leaves_the_decision_pending(
    client: TestClient, provider: Provider, monkeypatch: pytest.MonkeyPatch
) -> None:
    consult = Consult(client)
    before, _ = consult.stream()
    monkeypatch.setenv("AI_USD_PER_DAY", "0.001")
    response = consult.decide()
    assert (response.status_code, response.json()) == (503, {"detail": USAGE_LIMIT})
    after, last = consult.stream()
    assert after == before
    assert last["event"] == "complete"
    # A rejection writes no report, so it needs no budget.
    assert consult.decide(approved=False).status_code == 200
    assert consult.stream()[0]["awaiting_signoff"]["status"] == "rejected"
    assert provider.sent["report"] == 0


def test_an_approval_that_loses_the_last_of_the_budget_goes_back_to_pending(
    client: TestClient, provider: Provider, monkeypatch: pytest.MonkeyPatch
) -> None:
    consult = Consult(client)
    consult.stream()

    async def room_a_moment_ago() -> None:
        monkeypatch.setenv("AI_CALLS_PER_DAY", "0")

    with monkeypatch.context() as patch:
        patch.setattr(ai_budget, "check_room_for_report", room_a_moment_ago)
        assert consult.decide().status_code == 200
        state, last = consult.stream()
    assert (state["status"], state["awaiting_signoff"]["status"]) == ("awaiting_signoff", "pending")
    assert last["event"] == "complete"
    assert consult.listed_status() == "awaiting_signoff"
    assert provider.sent["report"] == 0

    monkeypatch.setenv("AI_CALLS_PER_DAY", "200")
    assert consult.decide().status_code == 200
    assert consult.stream()[0]["report"] == "the report"


def test_an_approved_run_resumed_after_a_restart_also_goes_back_to_pending(
    client: TestClient, provider: Provider, monkeypatch: pytest.MonkeyPatch
) -> None:
    provider.before["report"] = lambda: httpx.Response(500)
    consult = Consult(client)
    consult.stream()
    consult.decide()
    deadline = time.monotonic() + 20
    while consults._running and time.monotonic() < deadline:
        time.sleep(0.05)
    monkeypatch.setenv("AI_CALLS_PER_DAY", "0")
    state, _ = consult.stream()
    assert (state["status"], state["awaiting_signoff"]["status"]) == ("awaiting_signoff", "pending")
    assert consult.listed_status() == "awaiting_signoff"


def test_repeating_a_failed_step_is_accounted_for_each_time(
    client: TestClient, database: str, provider: Provider
) -> None:
    provider.before["proposal"] = lambda: httpx.Response(500)
    consult = Consult(client)
    deadline = time.monotonic() + 20
    while not (provider.sent["proposal"] and not consults._running) and time.monotonic() < deadline:
        time.sleep(0.05)
    for _ in range(3):
        with pytest.raises(httpx.HTTPStatusError):
            consult.stream()
    assert provider.sent["proposal"] == 4
    assert [outcome for _, outcome, _ in entries(database)].count("failed") == 4
    assert_every_request_is_accounted_for(database, provider)


def test_a_consultation_cannot_start_without_the_database(
    client: TestClient, provider: Provider, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def unavailable(*_: object) -> None:
        raise OSError("connection refused at 10.0.0.1")

    monkeypatch.setattr(ai_budget, "_run_function", unavailable)
    patient, _, _ = patient_a()
    response = client.post(
        "/consults", json={"patient": patient.model_dump(mode="json"), "regimen": []}
    )
    assert (response.status_code, response.json()) == (503, {"detail": "the service is unavailable"})
    assert not provider.sent
