# Document Extraction API

[![CI](https://github.com/mathif92/doc-extractor/actions/workflows/ci.yml/badge.svg)](https://github.com/mathif92/doc-extractor/actions/workflows/ci.yml)

Upload an invoice or receipt, get validated structured JSON back.

Built with FastAPI, Postgres (also the job queue), async SQLAlchemy 2.0, and the
Anthropic SDK for extraction.

> Status: **Task 01 (foundation) complete** — health endpoints only; no upload
> or extraction yet (Tasks 02–04). CI is green on `main`.
> See `PROGRESS.md` and `docs/task-01-summary.md`.

## Requirements

- Python 3.14 (the repo pins it in `.python-version`)
- [uv](https://docs.astral.sh/uv/)
- Docker with Compose (for Postgres)

## Run it

```sh
cp .env.example .env          # optional locally; defaults match docker-compose.yml
make up                       # start Postgres 16 on :55433
uv sync                       # create .venv and install deps
make migrate                  # apply Alembic migrations
make run                      # uvicorn with reload on :8000
```

```sh
curl -i localhost:8000/healthz   # 200, no DB access
curl -i localhost:8000/readyz    # 200 when Postgres answers SELECT 1, else 503
```

## Docker

```sh
docker build -t docextract .
# apply migrations with the same image, then run the API:
docker run --rm --network host --env-file .env docextract alembic upgrade head
docker run --rm --network host --env-file .env -p 8000:8000 docextract
```

The image runs as non-root uid `10001`; the same image will run the worker with a
different command once Task 03 lands. `--network host` is only so `localhost:55433`
in `.env` reaches the compose Postgres from inside the container.

## Develop

```sh
make check      # lint + typecheck + test (what CI runs)
make fmt        # format and autofix
make down       # stop Postgres, keep data
```

Tests need Postgres (compose locally, the service container in CI); override the
target with `TEST_DATABASE_URL`. Pure config tests do not need it. The suite
applies migrations once, truncates tables between tests, and uses a throwaway
database for the migration up/down test.

## Layout

```
app/          application code (config, db, models, routers, services, llm)
migrations/   Alembic migrations
tests/        pytest suite; integration tests use the compose Postgres
```

## Decisions and progress

- `PROGRESS.md`: current task/step, so a fresh session can resume.
- `docs/decisions.md`: one-line assumptions made along the way.
- `BACKLOG.md`: ideas kept out of the current scope.
