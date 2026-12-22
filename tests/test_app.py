from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
from fastapi import Depends, FastAPI

from app.db import get_session

FAKE_SESSION = object()


async def _fake_get_session() -> AsyncIterator[object]:
    yield FAKE_SESSION


async def test_dependency_override_replaces_get_session(
    app: FastAPI,
    client: httpx.AsyncClient,
    dependency_overrides: dict[Callable[..., Any], Callable[..., Any]],
) -> None:
    @app.get("/_test/session")
    async def _read_session(session: Any = Depends(get_session)) -> dict[str, str]:  # noqa: B008
        return {"session": "fake" if session is FAKE_SESSION else "real"}

    dependency_overrides[get_session] = _fake_get_session

    response = await client.get("/_test/session")

    assert response.status_code == 200
    assert response.json() == {"session": "fake"}
