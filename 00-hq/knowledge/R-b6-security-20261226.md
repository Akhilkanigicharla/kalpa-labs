# R-b6-security-20261226 · Weekly security + engineering review of 06-finops (from its eng-check)

_Agent: Guard · model gemma-4-31b-it · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-26T01:22:52Z · status: waits for the free editor (closer.py)_

**Weekly security + engineering review – 06-finops (eng-check)**

Verdict: HOLD
Reason: Critical security controls (Rate Limiting, Authorization, Input Validation) are marked as "manual" in `06-finops/design/eng-check.md` and remain unverified.

| # | Risk (one-line) | Exact fix | Test that proves the fix |
|---|-----------------|-----------|--------------------------|
| 2 | **No verified rate-limit (UNVERIFIED)** – could allow credential-stuffing or DoS. | Implement rate-limit middleware on all public endpoints and log violations. | Automated integration test that sends requests exceeding the limit and asserts HTTP 429 is returned. |
| 6 | **Authorization not validated (UNVERIFIED)** – privileged actions may be performed by any authenticated user. | Add role-based access checks for every endpoint that modifies financial data; reject with 403 when role is missing. | Unit test that authenticates as a non-admin user, calls a protected endpoint, and expects HTTP 403. |
| 7 | **Input validation missing (UNVERIFIED)** – malformed or malicious payloads could cause crashes or injection. | Define schemas for all request bodies and reject non-conforming inputs with 400. | Test suite that posts invalid JSON to each endpoint and verifies a 400 response. |
| 9 | **Error handling vague (UNVERIFIED)** – stack traces may leak internal details. | Centralised error handler that maps exceptions to generic error messages and returns a standard JSON error response. | End-to-end test that forces an exception and checks the response body contains no stack trace. |
| 13 | **Backups not documented or automated (UNVERIFIED)** – data loss risk on storage failure. | Schedule automated snapshots of the primary database to a separate storage location and verify integrity. | Test that runs the backup script, restores the snapshot to a temporary DB, and asserts record counts match. |

*All other "manual" items (e.g., Load Balancing, Environment Variables, Caching, etc.) are UNVERIFIED per KALPA RULES.*
