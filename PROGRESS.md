# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | in progress | Steps 1-4 done |
| 02 Auth + upload API | not started | |
| 03 Worker + LLM extraction | not started | |
| 04 Observability, deploy, portfolio | not started | |

## Current state

Task 01, Steps 1-4 of 6 complete: skeleton + tooling; settings/factory/health/
logging; `app/db.py` (engine, sessionmaker, `get_session`, `Base`); `app/models.py`
(ApiKey, Document, DocumentBlob, Extraction, `DocumentStatus` enum); async Alembic
(`migrations/env.py`, handwritten `0001_initial`). Verified `upgrade head`,
`alembic check` (no drift), `downgrade base` (no leftover tables/enum), re-upgrade.
21 tests pass. Local `.env` exists (gitignored) copied from `.env.example`.

Next: Step 5 — `tests/conftest.py` harness: session-scoped test DB + migrations,
per-test isolation by truncating tables, `httpx.AsyncClient` over `ASGITransport`,
dependency override helper; centralize the duplicated env fixture; add migration
up/down test and readyz-with-real-DB coverage.
