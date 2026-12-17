# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | in progress | Step 1 (project init) done |
| 02 Auth + upload API | not started | |
| 03 Worker + LLM extraction | not started | |
| 04 Observability, deploy, portfolio | not started | |

## Current state

Task 01, Step 1 of 6 complete: repo initialized, uv project with Python 3.14,
tooling config (ruff/mypy/pytest), Makefile, docker-compose Postgres, env example.

Next: Step 2 — `app/config.py` (pydantic-settings), `create_app()` with lifespan,
`/healthz` + `/readyz`, structlog JSON logging with request-id middleware.
