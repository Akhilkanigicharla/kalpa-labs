# R-b7-security-20261220 · Weekly security + engineering review of 07-trading (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-19T19:50:35Z · status: needs Akhil/Claude review_

**Weekly security + engineering review – missing or un‑tested items**

| # | Risk (one line) | Exact fix | Test that proves it |
|---|-----------------|-----------|----------------------|
| 1 | No rate‑limit / brute‑force protection – attackers can flood APIs or guess passwords. | Add middleware (e.g., Redis‑backed) that caps requests to **UNVERIFIED** × per minute per IP and locks an account after **UNVERIFIED** failed logins. | Integration test: send > limit requests → 429 response; repeat failed logins → account locked, 403 response. |
| 2 | Authorization not enforced – privileged actions may be performed by any logged‑in user. | Implement role‑based access control (RBAC) and check permissions on every protected endpoint. | Unit test: call a privileged API with a non‑admin token → 403 response; same call with admin token → success. |
| 3 | Input validation missing – malformed or malicious data can reach the server. | Add server‑side schema validation (e.g., Pydantic) for all request bodies and query params; reject invalid data with 400. | End‑to‑end test: submit payload with wrong types/extra fields → 400 response; valid payload → 200/201. |
| 4 | Error handling is manual – stack traces or generic 500s may leak info. | Install a global error handler that logs the exception internally and returns a generic JSON error with proper status code. | Test: trigger an exception (e.g., divide‑by‑zero) → response is 500 with no stack trace, and log entry is created. |
| 5 | No automated backups – data loss risk if the DB fails. | Schedule daily encrypted DB dumps, store them in a secure bucket, and keep **UNVERIFIED**‑day retention. | Script test: run the backup job, then restore the dump to a fresh DB and verify data integrity. |

*Note: The engineering checklist marks many items as “manual”. Those items (load balancing, caching, monitoring, etc.) remain to be addressed in future sprints.*
