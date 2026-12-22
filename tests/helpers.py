"""Test helpers shared by fixtures and test modules (no pytest fixtures here)."""

import os

from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.config import Environment, Settings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Compose Postgres locally; the CI workflow points this at its service container.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://docextract:docextract@localhost:55433/docextract",
)
# Nothing listens on port 1: used for "database down" readiness checks.
DEAD_DATABASE_URL = "postgresql+asyncpg://docextract:docextract@127.0.0.1:1/docextract"


def make_settings(database_url: str) -> Settings:
    # _env_file=None: tests never read a developer's local .env.
    return Settings(
        _env_file=None,
        database_url=database_url,
        env=Environment.TEST,
        log_level="WARNING",
    )


def alembic_config(database_url: str) -> Config:
    config = Config(os.path.join(ROOT, "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


async def truncate_all(database_url: str) -> None:
    """Empty every application table. Only foreign keys between tables, no outside refs."""
    engine = create_async_engine(database_url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            tables_exist = await conn.scalar(
                text("SELECT to_regclass('public.documents') IS NOT NULL")
            )
            if tables_exist:
                await conn.execute(
                    text("TRUNCATE TABLE extractions, document_blobs, documents, api_keys")
                )
    finally:
        await engine.dispose()
