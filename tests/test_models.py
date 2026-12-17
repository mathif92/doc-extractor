import os
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import Environment, Settings
from app.db import create_engine, create_sessionmaker
from app.models import ApiKey, Document, DocumentBlob, DocumentStatus, Extraction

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


def _settings() -> Settings:
    return Settings(database_url=TEST_DATABASE_URL, env=Environment.TEST, log_level="WARNING")


def _new_key() -> ApiKey:
    return ApiKey(name="test", prefix="abcd1234", key_hash=uuid.uuid4().bytes)


def _new_document(api_key_id: uuid.UUID, sha256: bytes) -> Document:
    return Document(
        api_key_id=api_key_id,
        filename="invoice.pdf",
        content_type="application/pdf",
        size_bytes=3,
        sha256=sha256,
    )


async def test_models_roundtrip_against_schema() -> None:
    engine = create_engine(_settings())
    session_factory = create_sessionmaker(engine)
    async with session_factory() as session:
        key = _new_key()
        session.add(key)
        await session.flush()

        doc = _new_document(key.id, uuid.uuid4().bytes)
        session.add(doc)
        await session.flush()
        session.add(DocumentBlob(document_id=doc.id, data=b"abc"))
        session.add(
            Extraction(
                document_id=doc.id,
                data={"vendor": "Acme"},
                model="test-model",
                input_tokens=10,
                output_tokens=5,
            )
        )
        await session.flush()
        await session.refresh(doc)

        assert doc.status is DocumentStatus.PENDING
        assert doc.attempts == 0
        assert doc.created_at is not None
        assert doc.next_attempt_at is not None

        blob = await session.get(DocumentBlob, doc.id)
        assert blob is not None
        assert blob.data == b"abc"

        extraction = (await session.execute(select(Extraction))).scalar_one()
        assert extraction.warnings == []
        assert extraction.data == {"vendor": "Acme"}

        await session.rollback()
    await engine.dispose()


async def test_deleting_document_cascades_to_blob_and_extraction() -> None:
    engine = create_engine(_settings())
    session_factory = create_sessionmaker(engine)
    async with session_factory() as session:
        key = _new_key()
        session.add(key)
        await session.flush()

        doc = _new_document(key.id, uuid.uuid4().bytes)
        session.add(doc)
        await session.flush()
        session.add(DocumentBlob(document_id=doc.id, data=b"abc"))
        session.add(
            Extraction(
                document_id=doc.id,
                data={},
                model="test-model",
                input_tokens=1,
                output_tokens=1,
            )
        )
        await session.flush()

        await session.delete(doc)
        await session.flush()

        assert await session.get(DocumentBlob, doc.id) is None
        remaining = await session.execute(
            select(Extraction).where(Extraction.document_id == doc.id)
        )
        assert remaining.scalar_one_or_none() is None

        await session.rollback()
    await engine.dispose()


async def test_duplicate_sha256_per_api_key_is_rejected() -> None:
    engine = create_engine(_settings())
    session_factory = create_sessionmaker(engine)
    async with session_factory() as session:
        key = _new_key()
        session.add(key)
        await session.flush()

        sha = uuid.uuid4().bytes
        session.add(_new_document(key.id, sha))
        await session.flush()
        session.add(_new_document(key.id, sha))

        with pytest.raises(IntegrityError):
            await session.flush()

        await session.rollback()
    await engine.dispose()
