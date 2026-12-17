# Task 02: API Keys, Upload and Result Endpoints (Week 1, ~6 hours)

## Prerequisite
Task 01 complete.

## Goal
A secure, well-designed REST API: create API keys via CLI, authenticate requests, upload documents, check status, fetch results (empty until Task 03), list and delete documents. Tenants are strictly isolated.

## Out of scope
The worker and LLM calls (documents stay `pending`), rate limiting, webhooks.

## Steps

### Step 1: API keys
- Key format: `dx_` + 32 bytes URL-safe random. Store only a **SHA-256 hash** and the first 8 characters as `prefix` (for identification). The full key is shown **once** at creation.
- `app/cli.py` (argparse or typer): `create-key --name NAME [--daily-limit N]`, `list-keys`, `revoke-key PREFIX`.
- Tests for generation, hashing, and revocation.
- Commit.

### Step 2: Auth dependency
- `Authorization: Bearer <key>` parsed in a FastAPI dependency `get_current_key` that hashes the presented key, looks it up, rejects revoked keys, and returns the key record.
- Uniform `401` response whether the key is missing, malformed, unknown, or revoked (no information leak).
- Commit.

### Step 3: Errors and conventions
- Consistent error body for all failures: `{"error": {"code": "...", "message": "...", "request_id": "..."}}`.
- Custom exception types + handlers (including FastAPI's validation errors reshaped to the same format).
- Endpoints live under `/v1`. Use proper status codes (`201`, `200` for duplicate, `404`, `409`, `413`, `415`, `422`, `401`).
- Commit.

### Step 4: Upload endpoint
`POST /v1/documents` (multipart, field `file`):
1. Read in chunks, enforcing `MAX_UPLOAD_BYTES` while reading (return `413` without buffering unbounded data).
2. **Detect type by magic bytes**, not only the client header: accept PDF, PNG, JPEG, and UTF-8 text. Otherwise `415`.
3. Compute SHA-256 while reading.
4. If `(api_key_id, sha256)` already exists, return **`200`** with the existing document and `"duplicate": true`. Otherwise insert document + blob in one transaction and return **`201`** with `Location` header, status `pending`.
5. Sanitize the stored filename (strip path components; cap length).
- Commit.

### Step 5: Read endpoints
- `GET /v1/documents/{id}`: status, timestamps, `error` object if failed.
- `GET /v1/documents/{id}/result`: `200` with extraction JSON if succeeded; `409` with a clear code if not ready; `404` if not found.
- `GET /v1/documents`: **keyset pagination** (`limit`, `cursor`), filter by `status`. Never loads blobs.
- `DELETE /v1/documents/{id}`: removes the document, blob, and extraction (`204`).
- All queries scoped to the authenticated key. Other tenants' IDs return `404`, never `403`.
- Commit.

### Step 6: OpenAPI polish
- Tags, summaries, response models, documented error responses and examples. Check `/docs` and `/openapi.json` render sensibly. Export `docs/openapi.json` via a script.
- Commit.

### Step 7: Tests
- Auth: missing/invalid/revoked key.
- Upload: valid PDF/PNG/JPEG/TXT, wrong type with a spoofed content-type header, oversized file (`413`), empty file, duplicate upload returns the same id, same file by two different keys makes two documents.
- Isolation: key A cannot read, list, or delete key B's documents.
- Pagination: no duplicates or gaps across pages, including when new documents arrive mid-pagination.
- Delete cascades.
- Commit.

## Acceptance criteria
- [ ] `python -m app.cli create-key --name demo` prints a key once; the DB holds only its hash.
- [ ] `curl -H "Authorization: Bearer ..." -F file=@invoice.pdf /v1/documents` returns `201`; repeating it returns `200` with `duplicate: true`.
- [ ] A text file renamed `.pdf` is rejected with `415`.
- [ ] A file over the limit is rejected with `413` without exhausting memory.
- [ ] Cross-tenant access always returns `404` (tests prove it).
- [ ] `/docs` shows a clean, accurate API reference.
- [ ] All checks pass.

## Defend it (study these)
1. Why hash API keys, and why is a plain SHA-256 acceptable here but not for user passwords?
2. Why detect file type by magic bytes?
3. Why `404` instead of `403` for another tenant's resource?
4. How does keyset pagination differ from `OFFSET`, and when does `OFFSET` break?
5. How does `Depends` work, and how do you override dependencies in tests?
