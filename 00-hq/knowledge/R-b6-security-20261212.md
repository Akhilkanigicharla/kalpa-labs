# R-b6-security-20261212 · Weekly security + engineering review of 06-finops (from its eng-check)

_Agent: Guard · model openai/gpt-oss-20b · Vigil: PASS (qwen/qwen3.8-27b) · 2026-12-11T18:41:13Z · status: needs Akhil/Claude review_

**Reality‑Check Snapshot – 06‑FinOps Engineering Review (R‑b6‑security‑20261212)**  

| # | Gap | Risk (one line) | Exact Fix | Test to Prove Fix | Status |
|---|-----|-----------------|-----------|-------------------|--------|
| 2 | **Rate Limiting** | Unchecked traffic can exhaust resources → DoS. | Add per‑IP / per‑API‑key rate limiter (e.g., 100 req/min) in the API gateway or middleware. | Send 150 requests in 30 s from same IP; expect 429 “Too Many Requests” after 100th. | UNVERIFIED |
| 7 | **Input Validation** | Malformed or malicious payloads can bypass business logic → Injection, XSS. | Enforce strict JSON/CSV schema validation on every endpoint; reject non‑conforming payloads with 400. | POST a payload with invalid field types; response status must be 400 and body contains validation error. | UNVERIFIED |
| 8 | **HTTP Status Codes** | Ambiguous client/server errors → poor UX & debugging. | Map every error path to a specific status (400, 401, 403, 404, 422, 500). | Trigger a known validation error; verify response status is 400 and error code matches spec. | UNVERIFIED |
| 9 | **Error Handling** | Unhandled exceptions leak stack traces → information disclosure. | Wrap all handlers in a global error middleware; log error, return generic 500 with “internal error” message. | Cause a deliberate exception (e.g., divide by zero in a test route); response must be 500 without stack trace. | UNVERIFIED |
| 13 | **Backups** | Data loss on crash or corruption. | Schedule nightly full DB backup to S3 with versioning; store checksum. | Simulate DB drop, restore from backup; verify data integrity and that backup exists in S3. | UNVERIFIED |
| 14 | **Caching** | Stale data served to users → inconsistent state. | Cache critical read‑only queries with TTL (e.g., 5 min) and invalidate on write. | Update a record, wait > TTL, then read; response must reflect updated value. | UNVERIFIED |
| 16 | **Logging** | Missing audit trail → compliance & forensic gaps. | Emit structured JSON logs for every request/response, including user ID, endpoint, status, and timestamp. | Perform a CRUD operation; grep logs for operation ID and verify all fields present. | UNVERIFIED |

> **Why “UNVERIFIED” matters** – The engineering check lists these items as *manual*; no automated evidence (screenshots, test‑results.json, or code snippets) is provided. Until a concrete test proves the implementation, the default stance is “NEEDS WORK.”  

**Bottom line** – These seven gaps are the most critical, each with a clear risk, a concrete fix, and a test that would demonstrate compliance. Without the tests, the project cannot claim production readiness.
