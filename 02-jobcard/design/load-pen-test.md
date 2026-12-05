# JobCard load + pen test (A313)

Row 64 (load) and row 107 (pen test) of ENGINEERING-CHECKS. Never run against production.

## Load test, 5 Dec 2026 (local, real handlers, fake Supabase + Meta with 20–150 ms per call)

Run: `node 02-jobcard/test/load_test.mjs [--users 50] [--md this-table.md]` (also in CI).

| Check | Result | Detail |
|---|---|---|
| no 5xx or crash | PASS | 0 bad |
| p95 under 5 s | PASS | p50 505 ms, p95 1774 ms, max 1928 ms |
| every technician billed, numbers unique per FY | PASS | 110 bills, 50 technicians, 0 with a repeated number |
| triple ✅ at once: no double bill | PASS | 0 technicians with extra bills, 0 missing |
| forged signatures: all 401 | PASS | 50/50 |

Requests: 290 in 5538 ms · status counts `{"forged 401":50,"webhook 200":240}`

**Found and fixed (5 Dec):** a ✅ tapped three times at once made three bills for one job card (130 bills where 110 were due). The ✅ step now takes the card with one compare-and-set UPDATE on `bot_sessions.updated_at` (Postgres re-checks the WHERE after the row lock, so only one tap wins); a failed save puts the card back.

## OWASP ZAP baseline scan

Not run yet: the 5 Dec cloud run had no GitHub API access to start an Actions job. Next: a manual `zap-preview.yml` workflow that serves the built site with its `netlify.toml` headers on localhost and runs the ZAP baseline; high findings fail the run.
