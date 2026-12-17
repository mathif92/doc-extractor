# Decisions

One-line assumptions chosen when a task was ambiguous.

## Task 01 — Foundation

- **Python 3.14, not 3.12** (owner decision): use the system CPython 3.14.4;
  `AGENTS.md` and `01-foundation.md` updated. All C-extension deps ship `cp314` wheels.
- **uv installed user-level** in `~/.local/bin` (already on PATH); no system packages.
- **No `testcontainers`**: tests read `TEST_DATABASE_URL` (compose locally, the CI
  Postgres service in CI). One less moving part; no Docker socket needed to test.
- **Test isolation by truncating tables** between tests, not transaction rollback:
  Task 03's worker commits on its own session, which rollback-based isolation
  cannot contain.
- **`pythonpath = ["."]` in pytest config**: the project is not installed into the
  venv, so this is what makes `import app` resolve from the repo root.
- **Compose image is `postgres:16-alpine`** (still Postgres 16): registry pulls
  fail in this environment because Docker's `pass` credential store is
  uninitialized; the alpine image is already cached locally.
- **Host port 55433, not 5432**: a host Postgres already listens on 127.0.0.1:5432.
- **`ruff` rule `S` (bandit) deferred** until auth/upload land in Task 02.
