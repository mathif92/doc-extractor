# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | in progress | Steps 1-2 done |
| 02 Auth + upload API | not started | |
| 03 Worker + LLM extraction | not started | |
| 04 Observability, deploy, portfolio | not started | |

## Current state

Task 01, Steps 1-2 of 6 complete: project skeleton + tooling; `Settings`
(pydantic-settings), `create_app()` factory with lifespan-owned engine,
`/healthz` + `/readyz`, structlog JSON logs with request-id middleware.
14 tests pass.

Next: Step 3 — `app/db.py` (move engine creation out of `main.py`, session
factory, `get_session` dependency, declarative `Base` with naming conventions).
