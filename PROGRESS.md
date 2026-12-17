# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | in progress | Steps 1-3 done |
| 02 Auth + upload API | not started | |
| 03 Worker + LLM extraction | not started | |
| 04 Observability, deploy, portfolio | not started | |

## Current state

Task 01, Steps 1-3 of 6 complete: skeleton + tooling; `Settings`, `create_app()`
with lifespan; `/healthz` + `/readyz`; structlog JSON + request-id middleware;
`app/db.py` with engine/sessionmaker factories, `Base` + naming conventions, and
`get_session` (rollback on error, no auto-commit). 18 tests pass.

Next: Step 4 — `app/models.py` (api_keys, documents, document_blobs, extractions),
Alembic async setup, initial migration; verify upgrade head / downgrade base.
