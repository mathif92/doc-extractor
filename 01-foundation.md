# Task 01: Foundation (Week 1, ~5 hours)

## Goal
A running FastAPI app with Postgres, migrations, a reliable test harness, CI, and a Docker image. No business endpoints yet beyond health checks.

## Out of scope
Auth, uploads, worker, LLM.

## Steps

### Step 1: Project init
- `uv init`, Python 3.14, `pyproject.toml` with dependencies: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `sqlalchemy[asyncio]`, `asyncpg`, `alembic`, `structlog`, `httpx`; dev: `pytest`, `pytest-asyncio`, `testcontainers[postgres]` (or use compose), `ruff`, `mypy`.
- Configure ruff (lint + format), mypy (strict for `app/`), pytest (asyncio mode auto).
- `Makefile`: `run`, `test`, `lint`, `fmt`, `typecheck`, `migrate`, `up`, `down`.
- `docker-compose.yml` (Postgres 16), `.env.example`, `.gitignore`, `README.md` skeleton, `PROGRESS.md`.
- Commit.

### Step 2: Config and app factory
- `app/config.py`: `Settings(BaseSettings)` with `DATABASE_URL`, `ENV` (dev|test|prod), `LOG_LEVEL`, `MAX_UPLOAD_BYTES` (default 10 MB), `LLM_MODEL`, `ANTHROPIC_API_KEY` (optional for now). Fail fast on invalid config at startup.
- `app/main.py`: `create_app()` factory with a lifespan that creates and disposes the DB engine.
- `app/routers/health.py`: `GET /healthz` (always 200), `GET /readyz` (runs `SELECT 1`; 503 if DB down).
- Configure `structlog` JSON logging with a request-id middleware (generate or accept `X-Request-ID`, echo it back).
- Commit.

### Step 3: Database layer
- `app/db.py`: async engine, `async_sessionmaker(expire_on_commit=False)`, and a `get_session` dependency that yields a session and handles rollback on error.
- SQLAlchemy 2.0 declarative base with naming conventions for constraints (needed for clean Alembic migrations).
- Commit.

### Step 4: Models and first migration
Alembic with async env configured. One migration creating:
- `api_keys`: `id` (uuid pk), `name`, `prefix` (text, first 8 chars of key), `key_hash` (bytea, unique), `created_at`, `revoked_at` (nullable), `daily_document_limit` (int, nullable).
- `documents`: `id` (uuid pk), `api_key_id` fk, `filename`, `content_type`, `size_bytes`, `sha256` (bytea), `status` (enum: `pending`, `processing`, `succeeded`, `failed`), `attempts` (int default 0), `next_attempt_at` (timestamptz, default now), `locked_at` (nullable), `last_error` (text nullable), `error_code` (text nullable), `created_at`, `updated_at`.
  - Unique `(api_key_id, sha256)`.
  - Partial index on `(next_attempt_at)` where `status = 'pending'`.
- `document_blobs`: `document_id` pk/fk (cascade delete), `data` (bytea). Kept separate so list queries never load file bytes.
- `extractions`: `id`, `document_id` (unique fk, cascade delete), `data` (jsonb), `warnings` (jsonb), `model` (text), `input_tokens` (int), `output_tokens` (int), `created_at`.
- ORM models in `app/models.py` matching exactly. Verify `alembic upgrade head` then `alembic downgrade base` both work.
- Commit.

### Step 5: Test harness
- `tests/conftest.py`: Postgres test database (testcontainers or the compose DB), migrations applied once per session, **each test isolated** (transaction rollback or truncate), an `httpx.AsyncClient` using `ASGITransport` against `create_app()`, and a way to override the `get_session` dependency.
- Tests: `/healthz` OK, `/readyz` OK with DB, `/readyz` 503 when the engine points at a dead DB, request-id echo, migrations up/down.
- Commit.

### Step 6: Docker and CI
- Multi-stage `Dockerfile` (uv for install, slim runtime image, non-root user, `CMD` runs uvicorn). A single image will run both the API and, later, the worker (different command).
- GitHub Actions workflow: ruff, mypy, pytest with a Postgres service, Docker build.
- Commit.

## Acceptance criteria
- [ ] `docker compose up -d && make migrate && make run` starts the API; `/healthz` and `/readyz` respond correctly.
- [ ] `alembic upgrade head` and `downgrade base` both succeed on a clean DB.
- [ ] `make lint typecheck test` all pass; tests are isolated and don't depend on order.
- [ ] Docker image builds and runs as a non-root user.
- [ ] CI workflow is green on a pushed branch.

## Defend it (study these)
1. Why Postgres for the queue instead of Redis/Celery, and when would that stop being a good choice?
2. What does `expire_on_commit=False` do and why does it matter in async SQLAlchemy?
3. How do tests stay isolated, and what would break if they weren't?
4. Why store file bytes in a separate table from document metadata?
5. How does `get_session` manage a transaction's lifecycle, and how does that differ from a Go `database/sql` handler?
