# Document Extraction API

Upload an invoice or receipt, get validated structured JSON back.

Built with FastAPI, Postgres (also the job queue), async SQLAlchemy 2.0, and the
Anthropic SDK for extraction.

> Status: **Task 01 (foundation) in progress.** Health endpoints only; no upload
> or extraction yet. See `PROGRESS.md`.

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

## Develop

```sh
make check      # lint + typecheck + test (what CI runs)
make fmt        # format and autofix
make down       # stop Postgres, keep data
```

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
