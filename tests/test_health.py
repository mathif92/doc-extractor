import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest

from app.config import Environment, Settings
from app.main import create_app

DEAD_DB_URL = "postgresql+asyncpg://docextract:docextract@127.0.0.1:1/docextract"
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://docextract:docextract@localhost:55433/docextract",
)
ENV_KEYS = (
    "DATABASE_URL",
    "ENV",
    "LOG_LEVEL",
    "MAX_UPLOAD_BYTES",
    "LLM_MODEL",
    "ANTHROPIC_API_KEY",
)


@pytest.fixture(autouse=True)
def _ignore_local_dotenv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def _settings(database_url: str) -> Settings:
    return Settings(database_url=database_url, env=Environment.TEST, log_level="WARNING")


@asynccontextmanager
async def _client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(settings)
    # ASGITransport does not run lifespan events, so enter them explicitly to create the engine.
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client


async def test_healthz_ok() -> None:
    async with _client(_settings(DEAD_DB_URL)) as client:
        response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_healthz_echoes_valid_request_id() -> None:
    async with _client(_settings(DEAD_DB_URL)) as client:
        response = await client.get("/healthz", headers={"X-Request-ID": "req-abc-123"})

    assert response.headers["X-Request-ID"] == "req-abc-123"


async def test_healthz_generates_request_id_when_missing() -> None:
    async with _client(_settings(DEAD_DB_URL)) as client:
        response = await client.get("/healthz")

    generated = response.headers["X-Request-ID"]
    assert len(generated) == 32
    assert all(c in "0123456789abcdef" for c in generated)


async def test_healthz_replaces_unsafe_request_id() -> None:
    async with _client(_settings(DEAD_DB_URL)) as client:
        response = await client.get("/healthz", headers={"X-Request-ID": "bad id!"})

    assert response.headers["X-Request-ID"] != "bad id!"


async def test_readyz_503_when_database_unreachable() -> None:
    async with _client(_settings(DEAD_DB_URL)) as client:
        response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}


async def test_readyz_200_when_database_reachable() -> None:
    async with _client(_settings(TEST_DATABASE_URL)) as client:
        response = await client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
