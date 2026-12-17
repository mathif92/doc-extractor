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
- **No module-level `app`**: served via `uvicorn app.main:create_app --factory`,
  so importing `app.main` in tests never builds `Settings` from the environment.
- **`make run` passes `--no-access-log`**: the request-id middleware emits the one
  JSON access log line per request instead of uvicorn's plain-text one.
- **Health routes read `app.state.engine`**, created and disposed in the lifespan;
  `/readyz` catches `Exception` (not `BaseException`) so cancellation still propagates.
- **`ANTHROPIC_API_KEY` is a `SecretStr`**; empty env strings become `None` for
  `LLM_MODEL` and `ANTHROPIC_API_KEY`.
- **Tests enter `app.router.lifespan_context(app)` explicitly** because httpx's
  `ASGITransport` does not run lifespan events (formalized in conftest in Step 5).
- **`get_session` does not auto-commit**: commits are explicit in the service layer
  so transaction boundaries are visible where the writes happen; exceptions roll back
  and re-raise. `sessionmaker` lives on `app.state.sessionmaker`, engine on `app.state.engine`.
- **Tests currently duplicate the env-cleaning fixture** across test modules;
  Step 5's `conftest.py` centralizes it.
