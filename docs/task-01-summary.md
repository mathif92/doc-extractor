# Task 01 summary — Foundation

## What was built

- **uv project on Python 3.14** (system interpreter, `.python-version`), locked deps
  (`uv.lock`), `ruff` (E,F,I,UP,B,ASYNC,RUF), `mypy` strict on `app/` (pydantic plugin),
  `pytest` + `pytest-asyncio` auto mode, `Makefile` targets
  (`up down run test lint fmt typecheck migrate revision check`).
- **App**: `app/config.py` (`Settings`, fail-fast validation, `SecretStr` for the
  Anthropic key), `app/main.py` (`create_app(settings=None)` factory, lifespan owns
  engine + sessionmaker; no module-level app), `app/logging.py` (structlog JSON;
  request-id middleware accepts a safe `X-Request-ID` or generates one, echoes it,
  logs one `http_request` line per request), `app/routers/health.py`
  (`GET /healthz`, `GET /readyz` running `SELECT 1`, 503 on any DB failure).
- **Database**: `app/db.py` (async engine, `async_sessionmaker(expire_on_commit=False)`,
  `get_session` with rollback-on-error and no auto-commit, `Base` + naming convention),
  `app/models.py` (`api_keys`, `documents`, `document_blobs`, `extractions`,
  `DocumentStatus` enum stored by value, unique `(api_key_id, sha256)`, partial index
  on pending `next_attempt_at`, cascade deletes), Alembic async env (URL from
  `Settings`) and handwritten `0001_initial`.
- **Tests**: `tests/helpers.py` + `tests/conftest.py` (session migration, truncate
  isolation, ASGI client, `dependency_overrides`), 23 tests incl. migration
  up/down round-trip in a throwaway database.
- **Packaging**: multi-stage non-root (uid 10001) `Dockerfile`, `.dockerignore`,
  GitHub Actions (`.github/workflows/ci.yml`: lint, test + Postgres 16 service,
  docker build + non-root check).

## How to run

```sh
make up          # compose Postgres 16 on :55433 (image postgres:16-alpine)
make migrate     # alembic upgrade head (reads .env / DATABASE_URL)
make run         # uvicorn app.main:create_app --factory --reload --no-access-log
curl -i localhost:8000/healthz
curl -i localhost:8000/readyz

make check       # lint + typecheck + test
docker build -t docextract .
docker run --rm --network host --env-file .env docextract alembic upgrade head
docker run --rm --network host --env-file .env -p 8000:8000 docextract
```

Local quirk: Docker 29 auto-detects the stale `/usr/local/bin/docker-credential-pass`
on this machine, so registry pulls need `PATH=/usr/bin:/bin docker ...`.

## Skipped

- CI has not run: the repo has no remote and nothing was pushed.
- No auth, upload, worker, metrics, or business endpoints (Tasks 02+).
- `ruff` bandit rules (`S`) deferred until auth/upload exist.
- Uvicorn's own non-access logs stay plain text until Task 04.

## Risks and decisions

All one-line decisions are in `docs/decisions.md`. Highest-signal ones:

- Postgres is also the queue (partial index already in place for Task 03).
- `postgres:16-alpine` (image offline) and port `55433` (5432 occupied by host) are
  local-environment adaptations; CI uses `postgres:16` on 5432.
- `TEST_DATABASE_URL` is the only test knob; tests never read `.env`.
- Truncate isolation, not rollback, because the Task 03 worker commits its own session.
- Handwritten initial migration; `alembic check` reports no drift.
- Docker pulls workaround + `pass` credential store left untouched.

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| `docker compose up -d && make migrate && make run`; `/healthz`, `/readyz` correct | Met | compose `Healthy`; `make run` served 200 `{"status":"ok"}` and 200 `{"status":"ready"}` with `X-Request-ID` headers |
| `alembic upgrade head` / `downgrade base` succeed on clean DB | Met | `tests/test_migrations.py` passed: fresh DB → tables + enum → base → only `alembic_version`, enum gone; DB dropped |
| `make lint typecheck test` pass; tests isolated, order-independent | Met | all pass; 23 tests forward and reverse order; 0 rows left in all tables |
| Image builds and runs as non-root | Met | `docker build` OK; `docker run --entrypoint id ... -u` → `10001`; container served `/healthz` 200, `/readyz` 200 |
| CI workflow green on a pushed branch | **Not met** | `git remote -v` empty; 6 commits on local `main`; workflow YAML valid but unexecuted until owner pushes |

## Defend it

1. **Why Postgres for the queue instead of Redis/Celery, and when would that stop
   being a good choice?**
   Job state and document state live in one database, so claiming a job
   (`SELECT … FOR UPDATE SKIP LOCKED`) and updating it commit in one transaction;
   there is no dual-write and no second system to run or back up. It stops being a
   good choice at very high job rates, when you need fan-out/delays/rate limits, or
   when long-held claim transactions hurt vacuum — then a broker (SQS, Redis Streams)
   or a Postgres queue extension (pgmq) earns its place.
2. **What does `expire_on_commit=False` do and why does it matter in async SQLAlchemy?**
   By default SQLAlchemy expires all loaded attributes on `commit()`, so the next
   attribute read triggers a lazy refresh — which needs sync I/O and raises in async
   code. Setting it to `False` keeps objects usable after commit, matching Go where
   you own your structs.
3. **How do tests stay isolated, and what would break if they weren't?**
   The session fixture migrates once; each `client`/`db_session` teardown truncates
   all four tables; the migration test uses a throwaway database. Without it, tests
   would collide on unique constraints (e.g. `(api_key_id, sha256)`), count stale
   rows, and pass only in one file order — rollback-only isolation would additionally
   break once the Task 03 worker commits outside the test's transaction.
4. **Why store file bytes in a separate table from document metadata?**
   Polling and queue-claim queries touch `documents` constantly and never need the
   blob; keeping up to 10 MB per row out of that table keeps it small and cache-hot.
   It also lets blob storage/lifecycle change independently, with a cascade delete
   between them.
5. **How does `get_session` manage a transaction's lifecycle, and how does that
   differ from a Go `database/sql` handler?**
   It yields one `AsyncSession` per request from the app's sessionmaker; SQLAlchemy
   begins a transaction on first use, FastAPI throws handler exceptions back into
   the generator (so `except` rolls back and re-raises), and the `async with` block
   closes the session, returning the connection to the pool. It never commits:
   service code commits explicitly. In Go you typically `BeginTx`/`Commit` per
   handler and `defer tx.Rollback()`; here the dependency plays the defer/cleanup
   role, and the session also carries an identity map and unit-of-work flush.
