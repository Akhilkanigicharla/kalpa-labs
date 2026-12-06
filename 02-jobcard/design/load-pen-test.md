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

<!-- zap:start -->
## OWASP ZAP baseline scan, 2026-12-06 (preview build on localhost, ZAP 2.17.1)

Run: Actions → `zap-preview` (manual), `python3 00-hq/site/tests/zap_preview.py serve` + ZAP container `zap-baseline.py`; any High fails the run.

**JobCard: High 0 · Medium 1 · Low 3 · Info 2**

| Risk | Alert | Plugin | URLs | Roadmap |
|---|---|---|---|---|
| Medium | CSP: style-src unsafe-inline | 10055 | 3 | accepted: style="" attributes only; scripts never inline (netlify.toml note) |
| Low | Cross-Origin-Embedder-Policy Header Missing or Invalid | 90004 | 1 | not needed (Low/Info) |
| Low | Cross-Origin-Resource-Policy Header Missing or Invalid | 90004 | 5 | not needed (Low/Info) |
| Low | Server Leaks Version Information via "Server" HTTP Response Header Field | 10036 | 5 | not needed (Low/Info) |
| Info | Modern Web Application | 10109 | 1 | not needed (Low/Info) |
| Info | Storable and Cacheable Content | 10049 | 5 | not needed (Low/Info) |
<!-- zap:end -->
