from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Environment, Settings

VALID_URL = "postgresql+asyncpg://docextract:docextract@localhost:55433/docextract"
ENV_KEYS = (
    "DATABASE_URL",
    "ENV",
    "LOG_LEVEL",
    "MAX_UPLOAD_BYTES",
    "LLM_MODEL",
    "ANTHROPIC_API_KEY",
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)  # ignore any developer .env
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_defaults() -> None:
    settings = Settings(database_url=VALID_URL)
    assert settings.env is Environment.DEV
    assert settings.log_level == "INFO"
    assert settings.max_upload_bytes == 10 * 1024 * 1024
    assert settings.llm_model is None
    assert settings.anthropic_api_key is None


def test_reads_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID_URL)
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "1234")
    monkeypatch.setenv("LLM_MODEL", "some-model")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")

    settings = Settings()

    assert settings.env is Environment.PROD
    assert settings.log_level == "DEBUG"
    assert settings.max_upload_bytes == 1234
    assert settings.llm_model == "some-model"
    assert settings.anthropic_api_key is not None
    assert settings.anthropic_api_key.get_secret_value() == "sk-test"


def test_missing_database_url_fails_fast() -> None:
    with pytest.raises(ValidationError, match="database_url"):
        Settings()


def test_database_url_requires_asyncpg_driver() -> None:
    with pytest.raises(ValidationError, match=r"postgresql\+asyncpg"):
        Settings(database_url="postgresql://docextract:docextract@localhost:55433/docextract")


def test_invalid_environment_rejected() -> None:
    with pytest.raises(ValidationError, match="env"):
        Settings(database_url=VALID_URL, env="staging")  # type: ignore[arg-type]


def test_max_upload_bytes_must_be_positive() -> None:
    with pytest.raises(ValidationError, match="max_upload_bytes"):
        Settings(database_url=VALID_URL, max_upload_bytes=0)


def test_empty_optional_strings_become_none() -> None:
    settings = Settings(database_url=VALID_URL, llm_model="", anthropic_api_key="")
    assert settings.llm_model is None
    assert settings.anthropic_api_key is None
