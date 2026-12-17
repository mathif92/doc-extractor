# Project: Document Extraction API (working name: `docextract`)

You are a coding agent (running in OpenCode) pair-programming with the project owner.

**About the owner:** senior backend engineer, strong in Go and system design, **new to Python/FastAPI**. This project is both a portfolio piece and a learning vehicle. The owner must be able to explain and defend every design decision and every file in a client call. Do not write code the owner cannot follow.

## What we are building

A REST API that turns uploaded documents (invoices/receipts) into structured JSON using an LLM:

1. Client uploads a PDF, PNG, JPEG, or TXT file (max 10 MB) with an API key.
2. API stores it, creates a job, and responds immediately (`202`/`201`) with a document id.
3. A background worker claims the job from Postgres, calls an LLM to extract structured fields, validates the output, and stores the result.
4. Client polls status and fetches the result JSON.
5. Re-uploading the same file (same SHA-256, same API key) does not create duplicate work.

It demonstrates: API design, auth, Postgres, a job queue, retries and failure handling, LLM integration with validated structured output, idempotency, testing, observability, and deployment.

## Hard constraints

- **Python 3.14**, dependency management with **uv**.
- **FastAPI**, **Pydantic v2** (+ `pydantic-settings`), **SQLAlchemy 2.0 (async, asyncpg)**, **Alembic**.
- **PostgreSQL is the only datastore and the job queue** (`FOR UPDATE SKIP LOCKED`). No Redis, no Celery for the MVP.
- LLM via the official **`anthropic`** Python SDK, behind an `Extractor` protocol so it can be faked in tests. Model ID comes from env (`LLM_MODEL`), never hardcoded.
- Logging: `structlog` JSON. Metrics: `prometheus-client`.
- Tooling: `ruff` (lint + format), `mypy`, `pytest`, `pytest-asyncio`, `httpx` (test client), Postgres for tests via `testcontainers` or `docker compose`.
- Full **type hints** everywhere; `mypy` must pass.
- Config from environment variables only. Never log document contents, API keys, or secrets.
- **Tests never call the real LLM.** Use `FakeExtractor`. A separate manual target (`make eval`) hits the real API.

## Repository layout (target)

```
app/
  main.py            # app factory, lifespan, router wiring
  config.py          # pydantic-settings
  db.py              # engine, session factory, get_session dependency
  models.py          # SQLAlchemy ORM models
  schemas.py         # Pydantic request/response models
  auth.py            # API key generation, hashing, dependency
  errors.py          # error types + handlers
  routers/           # documents.py, health.py
  services/          # documents.py, queue.py
  llm/               # base.py (Protocol), anthropic_client.py, fake.py, prompts.py, extraction_schema.py
  worker.py          # `python -m app.worker`
  cli.py             # `python -m app.cli create-key ...`
migrations/
tests/
scripts/
docs/
tasks/
```

## How you must work

1. **Work on exactly one task file at a time**, from `tasks/`. Start with `tasks/01-foundation.md`. Do not start the next until the owner says so.
2. **Plan first, in Plan mode.** Read the task file fully and reply with a short plan (steps, files, open questions). Do not edit files while planning. The owner switches to Build mode to implement.
3. **Small steps.** Each numbered step ends in a working, tested, committed state. One git commit per step with a clear message. Never push, force-push, or rewrite history.
4. **Teach as you go (important).** When you first use a Python/FastAPI concept the owner is unlikely to know (async context managers, `Depends`, Pydantic validators, SQLAlchemy session lifecycle, pytest fixtures, `asyncio` tasks and cancellation), add a 2-4 line note in your step summary mapping it to the Go equivalent (e.g. `Depends` vs constructor injection, `asyncio.Semaphore` vs buffered channel, `asyncio.CancelledError` vs `context.Context` cancellation). Don't bloat code comments with tutorials; comment only non-obvious *why*.
5. **Prefer explicit over clever.** No metaclass magic, no deep inheritance, no decorators that hide control flow beyond the framework's own. Small functions, plain data classes.
6. **Tests are part of the work.** Unit tests for pure logic; integration tests against real Postgres for anything touching the DB.
7. **Before each commit run** `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`, and `uv run pytest -q`. Show the real output; do not just claim they passed.
8. **Stay in scope.** Out-of-scope ideas go in `BACKLOG.md`, not into code.
9. **Ask before risky actions:** deleting files you didn't create, resetting databases, installing system packages, or anything that calls external services with real credentials. Never ask for or print real secrets.
10. **Keep context lean.** Read only what you need. Maintain `PROGRESS.md` (current task/step, done, next) so a fresh session can resume.
11. **End of each task:** produce a summary (what was built, how to run it, what was skipped, risks/decisions), update `README.md`, tick `PROGRESS.md`, and include a **"Defend it" section**: 5 questions a client might ask about this part of the system, with short answers, so the owner can study them.
12. Ambiguous decision? State your assumption in one line, choose the simpler option, and note it in `docs/decisions.md`.

## LLM safety notes

- Document contents are **untrusted input** (prompt injection is possible). The model's only output channel is a schema-constrained tool call; the system has no other tools and executes nothing from model output. Validate everything against Pydantic models.
- Log token usage and model name per extraction, never the content.

## Definition of done (every task)

- `ruff`, `mypy`, and `pytest` all pass.
- Runs locally with `docker compose up -d` + `uv run uvicorn app.main:app` (and the worker, once it exists).
- Task acceptance criteria are met, with evidence.
- `.env.example` is up to date and no secrets are committed.

## Task order

1. `tasks/01-foundation.md`: project skeleton, DB, migrations, test harness, CI, Docker
2. `tasks/02-auth-upload-api.md`: API keys, upload/status/result endpoints, errors, isolation
3. `tasks/03-worker-llm-extraction.md`: queue, worker, LLM extraction, validation, retries, idempotency, eval
4. `tasks/04-observability-deploy-portfolio.md`: logging/metrics, cost controls, deploy, portfolio-ready docs
