import httpx

from app.main import create_app
from tests.helpers import DEAD_DATABASE_URL, make_settings


async def test_healthz_ok(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_healthz_echoes_valid_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz", headers={"X-Request-ID": "req-abc-123"})

    assert response.headers["X-Request-ID"] == "req-abc-123"


async def test_healthz_generates_request_id_when_missing(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz")

    generated = response.headers["X-Request-ID"]
    assert len(generated) == 32
    assert all(c in "0123456789abcdef" for c in generated)


async def test_healthz_replaces_unsafe_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz", headers={"X-Request-ID": "bad id!"})

    assert response.headers["X-Request-ID"] != "bad id!"


async def test_readyz_200_when_database_reachable(client: httpx.AsyncClient) -> None:
    response = await client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


async def test_readyz_503_when_database_unreachable() -> None:
    app = create_app(make_settings(DEAD_DATABASE_URL))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            response = await client.get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}
