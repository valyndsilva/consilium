import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes import keep_alive

TOKEN = "test-keep-alive-token"


@pytest.fixture
def queries(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    made: list[str] = []

    async def record_query() -> None:
        made.append("query")

    monkeypatch.setattr(keep_alive, "touch_database", record_query)
    return made


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.include_router(keep_alive.router)
    return TestClient(app)


def test_valid_token_makes_one_query(
    client: TestClient, queries: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KEEP_ALIVE_TOKEN", TOKEN)
    response = client.post("/keep-alive", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert queries == ["query"]


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {b"Authorization": b"Bearer wrong"},
        {b"Authorization": TOKEN.encode()},
        {b"Authorization": b"Bearer "},
        {b"Authorization": b"Bearer t\xe9"},
    ],
)
def test_bad_credentials_never_reach_the_database(
    client: TestClient,
    queries: list[str],
    monkeypatch: pytest.MonkeyPatch,
    headers: dict[bytes, bytes],
) -> None:
    monkeypatch.setenv("KEEP_ALIVE_TOKEN", TOKEN)
    assert client.post("/keep-alive", headers=headers).status_code == 401
    assert queries == []


@pytest.mark.parametrize("configured", [None, ""])
def test_missing_configuration_closes_the_endpoint(
    client: TestClient,
    queries: list[str],
    monkeypatch: pytest.MonkeyPatch,
    configured: str | None,
) -> None:
    if configured is None:
        monkeypatch.delenv("KEEP_ALIVE_TOKEN", raising=False)
    else:
        monkeypatch.setenv("KEEP_ALIVE_TOKEN", configured)
    response = client.post("/keep-alive", headers={"Authorization": "Bearer "})
    assert response.status_code == 503
    assert queries == []
