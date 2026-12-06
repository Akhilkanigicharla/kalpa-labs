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

<!-- zap:start -->
## OWASP ZAP baseline scan, 2026-12-06 (preview build on localhost, ZAP 2.17.1)

Run: Actions → `zap-preview` (manual), `python3 00-hq/site/tests/zap_preview.py serve` + ZAP container `zap-baseline.py`; any High fails the run.

**BotBhai: High 0 · Medium 5 · Low 4 · Info 3**

| Risk | Alert | Plugin | URLs | Roadmap |
|---|---|---|---|---|
| Medium | CSP: Failure to Define Directive with No Fallback | 10055 | 2 | A424 (frame-ancestors on the chat page) |
| Medium | CSP: Wildcard Directive | 10055 | 5 | accepted: img-src https: shows customers' own photo links |
| Medium | CSP: style-src unsafe-inline | 10055 | 5 | accepted: style="" attributes only; scripts never inline (netlify.toml note) |
| Medium | Missing Anti-clickjacking Header | 10020 | 1 | A424 (chat page is framed by widget.js on purpose; owner pages DENY) |
| Medium | Sub Resource Integrity Attribute Missing | 90003 | 5 | A424 (Google Fonts CSS changes per browser, so no SRI: self-host the fonts) |
| Low | Cross-Origin-Embedder-Policy Header Missing or Invalid | 90004 | 4 | not needed (Low/Info) |
| Low | Cross-Origin-Opener-Policy Header Missing or Invalid | 90004 | 4 | not needed (Low/Info) |
| Low | Cross-Origin-Resource-Policy Header Missing or Invalid | 90004 | 5 | not needed (Low/Info) |
| Low | Server Leaks Version Information via "Server" HTTP Response Header Field | 10036 | 5 | not needed (Low/Info) |
| Info | Information Disclosure - Suspicious Comments | 10027 | 4 | not needed (Low/Info) |
| Info | Storable and Cacheable Content | 10049 | 5 | not needed (Low/Info) |
| Info | Storable but Non-Cacheable Content | 10049 | 1 | not needed (Low/Info) |
<!-- zap:end -->
