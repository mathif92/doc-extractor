# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | in progress | Steps 1-5 done |
| 02 Auth + upload API | not started | |
| 03 Worker + LLM extraction | not started | |
| 04 Observability, deploy, portfolio | not started | |

## Current state

Task 01, Steps 1-5 of 6 complete: skeleton + tooling; settings/factory/health/
logging; db layer; models + Alembic async env + `0001_initial`; test harness in
`tests/conftest.py` + `tests/helpers.py` (migrated test DB, truncate isolation,
ASGI client, `dependency_overrides`), migration round-trip test. 23 tests pass in
forward and reverse order, leave no rows. Local `.env` exists (gitignored).

Next: Step 6 — multi-stage non-root `Dockerfile`, `.dockerignore`, GitHub Actions
workflow (ruff, mypy, pytest with Postgres service, Docker build). NOTE: Docker
registry pulls fail in this environment (uninitialized `pass` credential store);
no `python:3.14-slim` image is cached locally, so the Docker build needs that
fixed first (or the owner approves a workaround).
