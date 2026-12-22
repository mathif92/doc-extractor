import asyncio

from alembic import command
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from tests.helpers import TEST_DATABASE_URL, alembic_config

MIGRATION_DB = "docextract_migrations_test"


def _url_string(url: URL) -> str:
    return url.render_as_string(hide_password=False)


async def _admin_execute(admin_url: URL, sql: str) -> None:
    engine = create_async_engine(
        _url_string(admin_url), isolation_level="AUTOCOMMIT", poolclass=NullPool
    )
    try:
        async with engine.connect() as conn:
            await conn.execute(text(sql))
    finally:
        await engine.dispose()


async def _table_names(url: URL) -> set[str]:
    engine = create_async_engine(_url_string(url), poolclass=NullPool)
    try:
        async with engine.connect() as conn:
            rows = await conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            )
            return set(rows.scalars().all())
    finally:
        await engine.dispose()


async def _document_status_enum_exists(url: URL) -> bool:
    engine = create_async_engine(_url_string(url), poolclass=NullPool)
    try:
        async with engine.connect() as conn:
            count = await conn.scalar(
                text("SELECT count(*) FROM pg_type WHERE typname = 'document_status'")
            )
            return bool(count)
    finally:
        await engine.dispose()


async def test_upgrade_head_and_downgrade_base_round_trip() -> None:
    # A dedicated database keeps this test independent of test ordering and of
    # whatever the shared test database currently contains.
    admin_url = make_url(TEST_DATABASE_URL).set(database="postgres")
    migration_url = make_url(TEST_DATABASE_URL).set(database=MIGRATION_DB)

    await _admin_execute(admin_url, f'DROP DATABASE IF EXISTS "{MIGRATION_DB}" WITH (FORCE)')
    await _admin_execute(admin_url, f'CREATE DATABASE "{MIGRATION_DB}"')
    try:
        # Alembic's env.py calls asyncio.run(); run it in a worker thread because
        # this test already has a running event loop.
        await asyncio.to_thread(command.upgrade, alembic_config(_url_string(migration_url)), "head")
        assert {"api_keys", "documents", "document_blobs", "extractions"} <= await _table_names(
            migration_url
        )
        assert await _document_status_enum_exists(migration_url)

        await asyncio.to_thread(
            command.downgrade, alembic_config(_url_string(migration_url)), "base"
        )
        assert await _table_names(migration_url) == {"alembic_version"}
        assert not await _document_status_enum_exists(migration_url)
    finally:
        await _admin_execute(admin_url, f'DROP DATABASE IF EXISTS "{MIGRATION_DB}" WITH (FORCE)')
