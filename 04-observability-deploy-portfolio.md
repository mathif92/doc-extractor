# Task 04: Observability, Cost Controls, Deploy, Portfolio Polish (Week 2, ~5 hours)

## Prerequisite
Tasks 01 to 03 complete.

## Goal
Make it production-shaped and client-ready: logs and metrics you could debug with, cost controls that protect against runaway LLM spend, a live deployment, and documentation that shows how you think.

## Out of scope
New features. Anything else goes to `BACKLOG.md`.

## Steps

### Step 1: Logging hygiene
- Every log line has `request_id` (and `document_id`/`job_id` where relevant) via `structlog` contextvars.
- **Add a test** that uploads a document containing a known marker string and a known API key, then asserts neither appears in captured logs.
- Commit.

### Step 2: Metrics
- `prometheus-client`, exposed at `/metrics`, protected by a bearer token from env (`METRICS_TOKEN`).
- Metrics: HTTP request count/latency by route and status, documents by status (gauge), queue depth, oldest pending age, extraction duration histogram, extraction outcomes (success/retry/permanent), LLM input/output tokens counter.
- The worker exposes metrics too (small HTTP server on a separate port) or writes shared counters via DB queries; choose the simpler option and note it in `docs/decisions.md`.
- Commit.

### Step 3: Cost controls
- Per-key **daily document limit** (`daily_document_limit` from Task 01): over the limit returns `429` with `Retry-After` and a clear error code. Count uploads that created new documents (not duplicates) in the last 24h.
- Global kill switch env var `EXTRACTION_ENABLED=false` that makes the worker idle (documents stay pending) so spend can be stopped instantly.
- Cap PDF size/pages if the SDK or API requires it, and reject unsupported documents with a clear error.
- Tests for limit enforcement and duplicates not counting.
- Commit.

### Step 4: Security pass
Work through and record results in `docs/security.md`:
- API keys hashed; revocation works; uniform 401s.
- Upload validation (size, magic bytes), no path traversal via filenames, blobs never served raw as executable content.
- Tenant isolation tests exist and pass.
- No secrets or document content in logs (test from Step 1).
- `uv run pip-audit` (or `uv pip audit` equivalent) clean or exceptions explained.
- Security headers on responses where relevant (`X-Content-Type-Options`, etc.).
- Commit.

### Step 5: Deploy
- Target **Fly.io or Railway** with managed Postgres; pick one and justify in `docs/decisions.md`.
- Two processes from the same image: `api` and `worker`. Migrations run as a release/pre-deploy command, **not** on app startup.
- Secrets via the platform's secret store. Health checks wired to `/readyz`.
- CI deploys on merge to `main` (or document a one-command manual deploy).
- Verify end to end against the live URL with a real upload, and note the URL in `README.md`. Put a low daily limit on the demo key.
- Document everything in `docs/deploy.md`.
- Commit.

### Step 6: Portfolio documentation
- `README.md`: one-paragraph pitch, architecture diagram (Mermaid), 60-second quickstart, `curl` examples, link to live docs, **design decisions and tradeoffs** table, known limitations, approximate cost per document (from `docs/evaluation.md`), and "what I'd do next".
- `docs/decisions.md`: tidy the decision log into readable entries (context, decision, alternatives, consequences).
- `docs/talking-points.md`: draft in plain language how to present this project to a client: the problem, the key design choices, failure handling, what went wrong during the build, and honest notes on Python vs Go differences. **The owner will rewrite this in their own words.**
- `scripts/demo.sh`: creates a key, uploads a sample, polls, prints the result.
- Do not invent metrics, customers, or claims. Only include numbers produced by this repo's own tests and eval.
- Commit.

### Step 7: Final review
- Re-run the full check suite from a clean clone (fresh `uv sync`, fresh DB) following only the README.
- List anything that required undocumented steps and fix the docs.
- Commit.

## Acceptance criteria
- [ ] The live deployment accepts an upload and returns a validated extraction.
- [ ] Logs contain no document contents or keys (test proves it).
- [ ] The daily limit and kill switch demonstrably cap LLM spend.
- [ ] A new reader can run the project locally in under 10 minutes using only the README.
- [ ] `docs/decisions.md`, `docs/security.md`, `docs/evaluation.md`, `docs/deploy.md`, and `docs/talking-points.md` exist and are accurate.
- [ ] All checks pass in CI.

## Defend it (study these)
1. What happens if the LLM provider is down for an hour? Walk through the system's behavior.
2. How would you control cost if a customer uploads 100,000 documents?
3. How would you scale this beyond one worker, and what would you change first?
4. What would you change to move from Postgres-as-queue to a dedicated queue, and when is that worth it?
5. What does your monitoring tell you at 3 a.m., and what's missing?
