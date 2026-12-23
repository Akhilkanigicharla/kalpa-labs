# R-b6-security-20261219 · Weekly security + engineering review of 06-finops (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-18T20:06:19Z · status: needs Akhil/Claude review_

**Weekly security + engineering review – finops (R‑b6‑security‑20261219)**  
*Status: **NEEDS WORK** – evidence missing for critical controls*  

| # | Risk (one‑line) | Exact fix (what must be added) | Test that proves it (must be runnable & captured) |
|---|----------------|--------------------------------|---------------------------------------------------|
| **2** | No rate‑limit → brute‑force, DoS, cost‑blowout. | Implement a middleware (e.g., `django‑ratelimit` or `express‑rate‑limit`) that caps **IP‑wise** requests to **/api/** at **30 req/min** with exponential back‑off on breach. | Automated integration test that fires **100 requests** from the same IP and asserts **429 Too Many Requests** after the 30th, plus log‑capture of the back‑off header. **UNVERIFIED** – no test file present. |
| **6** | Authorization gaps → privilege escalation, data leakage. | Add role‑based access control (RBAC) checks on every protected endpoint, stored in a **policy matrix** (e.g., `policy.yml`) and enforced by a decorator that returns **403 Forbidden** on mismatch. | End‑to‑end test suite that logs in as a **viewer** and attempts a **POST /finance/report**; expects **403** and verifies audit log entry. **UNVERIFIED** – no such test in repo. |
| **7** | Input validation absent → injection, malformed payloads. | Introduce schema validation (e.g., `pydantic` for Python or `Joi` for Node) on all request bodies, rejecting anything that fails the schema with **400 Bad Request**. | Unit test feeding **SQL‑injection strings** (`' OR 1=1--`) to the validation layer and asserting a **400** response; also test a valid payload passes. **UNVERIFIED** – validation code not visible. |
| **13** | No backups → permanent data loss on hardware failure. | Configure daily encrypted snapshots of the primary database to a secure bucket, retain **30 days**, and verify restoration scripts run in a staging environment. | Cron‑job test that triggers the snapshot, then runs the restore script and checks that a known record (`SELECT * FROM users WHERE email='test@demo.com'`) reappears unchanged. **UNVERIFIED** – backup schedule not in repo. |
| **81** | Missing CSP → XSS, data‑exfiltration via malicious scripts. | Add a **Content‑Security‑Policy** header (e.g., `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; object-src 'none'; base-uri 'self';`) to all HTTP responses via the web server or middleware. | Selenium‑based security scan that loads a page with an injected `<script>alert(1)</script>` and asserts the script is blocked (no alert) and the CSP header is present in the response. **UNVERIFIED** – no header or test shown. |

> **Bottom line:** five critical items remain **UNVERIFIED**; without concrete code, config, and automated proof the finops service cannot be declared production‑ready. 🚩
