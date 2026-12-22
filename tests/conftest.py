"""Shared fixtures: migrated test database, isolated rows, app and HTTP client."""

from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any

import httpx
import pytest
from alembic import command
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db import create_engine, create_sessionmaker
from app.main import create_app
from tests.helpers import TEST_DATABASE_URL, alembic_config, make_settings, truncate_all


@pytest.fixture(scope="session")
def database_url() -> str:
    # Apply migrations once for the whole session; tests never manage schema.
    # command.upgrade() runs env.py, which calls asyncio.run() itself, so this
    # must stay a sync fixture (no running event loop here).
    command.upgrade(alembic_config(TEST_DATABASE_URL), "head")
    return TEST_DATABASE_URL


@pytest.fixture
def settings(database_url: str) -> Settings:
    return make_settings(database_url)


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
async def client(app: FastAPI, database_url: str) -> AsyncIterator[httpx.AsyncClient]:
    # ASGITransport does not run lifespan events; enter them so the app creates
    # and disposes its engine. Truncate afterwards so rows never leak between tests.
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client
    await truncate_all(database_url)


@pytest.fixture
async def db_session(settings: Settings, database_url: str) -> AsyncIterator[AsyncSession]:
    engine = create_engine(settings)
    session_factory = create_sessionmaker(engine)
    async with session_factory() as session:
        yield session
    await engine.dispose()
    await truncate_all(database_url)


@pytest.fixture
def dependency_overrides(
    app: FastAPI,
) -> Iterator[dict[Callable[..., Any], Callable[..., Any]]]:
    """Mutate the dict to override FastAPI dependencies; cleared after each test."""
    yield app.dependency_overrides
    app.dependency_overrides.clear()
