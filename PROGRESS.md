# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | built locally; CI pending push | Steps 1-6 done; criteria 1-4 verified; criterion 5 needs a push |
| 02 Auth + upload API | not started | |
| 03 Worker + LLM extraction | not started | |
| 04 Observability, deploy, portfolio | not started | |

## Current state

Task 01, Steps 1-6 of 6 complete: skeleton + tooling; settings/factory/health/
logging; db layer; models + Alembic async env + `0001_initial`; test harness
(`tests/conftest.py` + `tests/helpers.py`); multi-stage non-root `Dockerfile`,
`.dockerignore`, `.github/workflows/ci.yml` (lint, test with Postgres 16 service,
docker build + non-root check). 23 tests pass. Image `docextract:local` built and
smoke-tested (`uid=10001`, `alembic current` → `0001_initial (head)`, `/healthz`
200, `/readyz` 200 via `--network host`). CI not run yet: needs a push.

Docker pulls on this machine only work with `/usr/local/bin` off `PATH`
(`PATH=/usr/bin:/bin docker ...`), because Docker 29 auto-detects the stale
`docker-credential-pass` there.

Finish-task 01 done: summary + Defend it in `docs/task-01-summary.md`.
Remaining: push a branch to make CI green (criterion 5), then owner says start
Task 02 (`02-auth-upload-api.md`: API keys, upload/status/result endpoints,
errors, isolation).
