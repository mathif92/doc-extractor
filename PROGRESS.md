# Progress

| Task | Status | Notes |
|---|---|---|
| 01 Foundation | in progress | Steps 1-6 done; awaiting finish-task |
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

Next: `/finish-task 01-foundation` (acceptance evidence, README/PROGRESS tick,
end-of-task summary + Defend it), then Task 02 on the owner's go-ahead. CI
acceptance ("green on a pushed branch") requires the owner to push.
