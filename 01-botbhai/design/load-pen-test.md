# BotBhai load + pen test (A313)

Row 64 (load) and row 107 (pen test) of ENGINEERING-CHECKS. Never run against production.

## Load test, 5 Dec 2026 (local, real handlers, fake Supabase + Meta with 20–150 ms per call)

Run: `node 01-botbhai/botbhai/tools/load_test.js [--users 50] [--md this-table.md]` (also in CI).

| Check | Result | Detail |
|---|---|---|
| no 5xx or crash | PASS | 0 bad |
| p95 under 5 s | PASS | p50 541 ms, p95 776 ms, max 934 ms |
| fast clicker gets 429 after 30 messages | PASS | 10 x 429 of 40 |
| same slot, capacity 1: never double booked | PASS | {"2026-12-07 7:00 PM":1} |
| forged signatures: all 401, nothing saved | PASS | 50/50 x 401, 0 leads saved |

Requests: 590 in 16065 ms · status counts `{"forged 401":50,"chat 200":230,"webhook 200":300,"chat 429":10}`
## OWASP ZAP baseline scan

Not run yet: the 5 Dec cloud run had no GitHub API access to start an Actions job. Next: a manual `zap-preview.yml` workflow that serves the built site with its `netlify.toml` headers on localhost and runs the ZAP baseline; high findings fail the run.
