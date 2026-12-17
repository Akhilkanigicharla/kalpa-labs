# R-b7-security-20261213 · Weekly security + engineering review of 07-trading (from its eng-check)

_Agent: Guard · model nvidia/nemotron-3-ultra-550b-a55b:free · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-12T20:10:02Z · status: needs Akhil/Claude review_

# Security + Engineering Review: 07-trading

**Source**: `07-trading/design/eng-check.md` — 113 items, 6 auto-pass, 107 manual/not-relevant.  
**Note**: Most checklist items are still **manual** and need to be addressed in future sprints. Only the six auto-pass rows are verified in the repo.

---

## Critical Gaps (5 combined rows)

| # | Checklist rows covered | Risk (one line) | Exact Fix | Test That Proves It |
|---|---|---|---|---|
| 1 | 2, 90 | No rate limiting or brute-force protection on login / API endpoints | Add middleware: per-IP request caps, exponential backoff, lockout after N failures (thresholds **UNVERIFIED**) | Load test: 100 rapid login attempts from one IP → 429 after limit, lockout window enforced |
| 2 | 81, 82, 83 | Missing security headers (CSP, HSTS, X-Frame-Options, Referrer-Policy) | Configure reverse proxy / middleware to send: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin` (exact CSP directives **UNVERIFIED**) | `curl -I` on every route → all four headers present with expected values |
| 3 | 7, 30, 31, 39 | No server-side input validation / sanitisation → XSS, SQLi, mass-assignment risk | Validate every request body/query/params with a schema library (e.g., Zod, Pydantic); reject unknown fields; escape output in templates | Fuzz test: send `<script>`, `' OR 1=1`, extra fields → all rejected / sanitised, no reflection in response |
| 4 | 9, 16, 17 | Errors bubble up as 500 with stack traces; no structured logs or alerting | Central error handler: log JSON (request-id, level, message), return generic 500 page, alert on error-rate spike (alert thresholds **UNVERIFIED**) | Trigger deliberate 500 → log entry exists in structured store, no stack trace in browser, alert fires |
| 5 | 13, 73 | No automated backups or disaster-recovery plan for DB / config | Schedule daily encrypted snapshots to off-site bucket; document RPO/RTO; test restore quarterly (retention period **UNVERIFIED**) | Restore latest snapshot to staging → data matches production checksum, downtime < RTO |

---

**Status**: NEEDS WORK — all five gaps are unverified in the repo. Each requires implementation + the test above before production certification.
