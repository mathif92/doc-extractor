# Decisions

One-line assumptions chosen when a task was ambiguous.

## Task 01 — Foundation

- **Python 3.14, not 3.12** (owner decision): use the system CPython 3.14.4;
  `AGENTS.md` and `01-foundation.md` updated. All C-extension deps ship `cp314` wheels.
- **uv installed user-level** in `~/.local/bin` (already on PATH); no system packages.
- **No `testcontainers`**: tests read `TEST_DATABASE_URL` (compose locally, the CI
  Postgres service in CI). One less moving part; no Docker socket needed to test.
- **Test isolation by truncating tables** between tests, not transaction rollback:
  Task 03's worker commits on its own session, which rollback-based isolation
  cannot contain.
- **`pythonpath = ["."]` in pytest config**: the project is not installed into the
  venv, so this is what makes `import app` resolve from the repo root.
- **Compose image is `postgres:16-alpine`** (still Postgres 16): registry pulls
  fail in this environment because Docker's `pass` credential store is
  uninitialized; the alpine image is already cached locally.
- **Host port 55433, not 5432**: a host Postgres already listens on 127.0.0.1:5432.
- **`ruff` rule `S` (bandit) deferred** until auth/upload land in Task 02.
- **No module-level `app`**: served via `uvicorn app.main:create_app --factory`,
  so importing `app.main` in tests never builds `Settings` from the environment.
- **`make run` passes `--no-access-log`**: the request-id middleware emits the one
  JSON access log line per request instead of uvicorn's plain-text one.
- **Health routes read `app.state.engine`**, created and disposed in the lifespan;
  `/readyz` catches `Exception` (not `BaseException`) so cancellation still propagates.
- **`ANTHROPIC_API_KEY` is a `SecretStr`**; empty env strings become `None` for
  `LLM_MODEL` and `ANTHROPIC_API_KEY`.
- **Tests enter `app.router.lifespan_context(app)` explicitly** because httpx's
  `ASGITransport` does not run lifespan events (formalized in conftest in Step 5).
- **`get_session` does not auto-commit**: commits are explicit in the service layer
  so transaction boundaries are visible where the writes happen; exceptions roll back
  and re-raise. `sessionmaker` lives on `app.state.sessionmaker`, engine on `app.state.engine`.
- **Tests are split into `tests/conftest.py` (fixtures) and `tests/helpers.py`
  (plain functions/URLs)**; settings in tests use `_env_file=None`.
- **Session `database_url` fixture runs `alembic upgrade head` once per session**
  via `command.upgrade()` (sync fixture; `env.py` calls `asyncio.run` internally).
- **Per-test isolation is truncation**, done in `client` / `db_session` fixture
  teardown, not autouse, so pure unit tests (`test_config.py`) never need Postgres.
- **`tests/test_migrations.py` uses a dedicated database** (`docextract_migrations_test`,
  created/dropped per test) so up/down can never disturb other tests; Alembic is
  invoked via `asyncio.to_thread` because its env calls `asyncio.run`.
- **`dependency_overrides` fixture yields `app.dependency_overrides`** and clears
  it after each test; a temporary test-only route proves overriding `get_session`.

## Task 01 — Step 6 (Docker + CI)

- **Docker registry workaround**: Docker 29 auto-detects the user-owned stale
  `/usr/local/bin/docker-credential-pass`; pulls only work with
  `PATH=/usr/bin:/bin docker ...` on this machine. No system files changed.
- **`Dockerfile` is multi-stage**: `python:3.14-slim` builder + `uv 0.13.17` copied
  from `ghcr.io/astral-sh/uv:0.13.17`; `uv sync --frozen --no-dev` into `/opt/venv`
  (deps layer cached on `pyproject.toml`/`uv.lock`); runtime copies venv + `app/`,
  `migrations/`, `alembic.ini`; uid `10001`; `HEALTHCHECK` on `/healthz`.
  `CMD` is uvicorn with `--factory --no-access-log`; migrations run with the same
  image via `alembic upgrade head`.
- **CI uses `actions/checkout@v7` and `astral-sh/setup-uv@v10.4.2`** (pinned to an
  exact version because setup-uv publishes no floating major tag; bumped from
  v4/v5 after the first green run warned about the deprecated Node 20 runtime).
- **Published at `github.com/mathif92/doc-extractor` (public)**, pushed via `gh`
  over HTTPS; git author/committer `mathif92 <mathif92@users.noreply.github.com>`.
- **Kit files (`AGENTS.md`, `outreach.md`, `0*-*.md`, `start/finish-task.md`) are
  untracked** and ignored in `.git/info/exclude` (local only) so they stay on disk
  without being published.
- **`TEST_DATABASE_URL` is the only test knob** (compose locally at `:55433`,
  Postgres 16 service at `localhost:5432` in CI).
- **Alembic URL comes from `Settings`**, not `alembic.ini` (single source of truth);
  `migrations/env.py` prefers an explicitly set `sqlalchemy.url` so tests can override.
- **`DocumentStatus` stored by value** (`values_callable`) so Postgres sees
  `pending/processing/succeeded/failed`, not member names; `downgrade` drops the
  enum type explicitly so `downgrade base` is clean.
- **`extractions.warnings` is NOT NULL with `'[]'::jsonb` default** (the task did
  not specify nullability; an extraction always has a warnings list).
- **No ORM `relationship()`s yet**: queries are explicit, avoiding async lazy-load
  traps (`MissingGreenlet`); cascade deletes are enforced by the database FK.
- **`documents.updated_at`** is updated by Python `onupdate=now()`, not a DB trigger.
- **Handwritten `0001_initial`** (not autogenerated) to control the enum type,
  the partial index, and the downgrade; `alembic check` confirms no drift.
