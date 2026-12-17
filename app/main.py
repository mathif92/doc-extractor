"""FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.logging import RequestIDMiddleware, configure_logging
from app.routers import health


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    # Creating the engine does not open a connection; /readyz checks it on demand.
    # The connect timeout keeps /readyz answering 503 instead of hanging.
    engine = create_async_engine(
        settings.database_url,
        pool_pre_ping=True,
        connect_args={"timeout": 3.0},
    )
    app.state.engine = engine
    try:
        yield
    finally:
        await engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Run with `uvicorn app.main:create_app --factory`."""
    settings = settings if settings is not None else Settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="docextract", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.add_middleware(RequestIDMiddleware)
    app.include_router(health.router)
    return app
