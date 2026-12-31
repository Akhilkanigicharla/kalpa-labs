# Engineering checks: botbhai

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (147) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py botbhai --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Security Headers: Strict-Transport-Security | PASS | in 01-botbhai/botbhai/netlify.toml |
| Security Headers: X-Content-Type-Options | PASS | in 01-botbhai/botbhai/netlify.toml |
| Security Headers: Referrer-Policy | PASS | in 01-botbhai/botbhai/netlify.toml |
| Security Headers: Permissions-Policy | PASS | in 01-botbhai/botbhai/netlify.toml |
| Content Security Policy | PASS | default-src 'self'; script-src 'self' https://challenges.clo |
| Clickjacking | PASS | frame-ancestors / X-Frame-Options |
| Inline JS vs CSP | PASS | none |
| Inline on*= handlers | PASS |  |
| Custom 404 page | PASS |  |
| target=_blank has rel=noopener | PASS |  |
| Encryption in Transit (no http:// links) | PASS |  |
| Secrets Management (no keys in browser code) | PASS |  |
| XSS sinks (innerHTML/eval with variables) | PASS | reviewed: page.js: BotBhai demo page script (moved verbatim from index.src.html, A220): fmt() escapes first; tables use esc(); widget.js: constant SVG markup |
| Rate Limiting: 01-botbhai/botbhai/core/functions/flow.js | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 01-botbhai/botbhai/core/functions/flow.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/push.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/push.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/adsbot.js | PASS | scheduled job, no public caller |
| Input caps: 01-botbhai/botbhai/core/functions/adsbot.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/telegram.js | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 01-botbhai/botbhai/core/functions/telegram.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/billing.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/billing.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/whatsapp.js | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 01-botbhai/botbhai/core/functions/whatsapp.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/housekeeping.js | PASS | scheduled job, no public caller |
| Input caps: 01-botbhai/botbhai/core/functions/housekeeping.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/onboard.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/onboard.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/activity.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/activity.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/comments.js | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 01-botbhai/botbhai/core/functions/comments.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/dayclose.js | PASS | scheduled job, no public caller |
| Input caps: 01-botbhai/botbhai/core/functions/dayclose.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/reminders.js | PASS | scheduled job, no public caller |
| Input caps: 01-botbhai/botbhai/core/functions/reminders.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/inbox.js | PASS | webhook: platform-signed, rate set by sender |
| Input caps: 01-botbhai/botbhai/core/functions/inbox.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/metaleads.js | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 01-botbhai/botbhai/core/functions/metaleads.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/admin.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/admin.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/leads.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/leads.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/paid.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/paid.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/chat.js | PASS | no limit |
| Input caps: 01-botbhai/botbhai/core/functions/chat.js | PASS | no input length cap |
| Rate Limiting: 01-botbhai/botbhai/core/functions/morning.js | PASS | scheduled job, no public caller |
| Input caps: 01-botbhai/botbhai/core/functions/morning.js | PASS | no input length cap |
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | 1 file(s) call AI, all with fallback |
| Graceful Degradation (browser fetch failures are caught) | PASS | 9 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | booking-figure.html: 126 KB |
| Timeouts (every server fetch() call has signal: AbortSignal.timeout) | PASS | 23 server file(s) checked per call |
| Email Normalisation (trim + lowercase before storing or looking up) | PASS | no hit |
| Real Names (apostrophes, accents, Indian scripts pass) | PASS | no hit |
| Relay and Alias Emails (Hide My Email, plus-addresses, long domains pass) | PASS | no hit |
| CORS Lockdown (no wildcard origin on routes that read a login) | PASS | no hit |
| Debug Mode Off in Production | PASS | no hit |
| Phone Photo Uploads (iPhone HEIC accepted: accept="image/*" or lists heic) | PASS | no photo input that shuts out HEIC |
| Authentication: login safety (tokens, JWT, roles, OTP, default passwords, account-exists replies) | PASS | no token in localStorage, JWTs verified, no default passwords |
| Cookies, logs, redirects (COOKIE-FLAGS, LOG-SECRET, OPEN-REDIRECT) | PASS | no cookie missing HttpOnly/Secure/SameSite, no secret logged, no request-built redirect |
| Injection (PATH-TRAVERSAL, TLS-OFF, SQL-STRING, CMD-INJECTION) | PASS | no request-built file path, TLS check left on, no string-built SQL or shell command |
| Pen-test attacks (rows 124-143: IP spoof, cache poisoning, weak random, ReDoS input, SSTI, bcrypt 72-byte, CBC, XXE, JWT alg, WebSocket origin, GraphQL aliases, prototype pollution, timing) | PASS | no spoofable IP header, no Math.random secret, no input-built regex, no template eval, no CBC, no XXE, WebSockets check Origin, JWT algorithms pinned |
| Database rules (RLS on every table, security_invoker views, DEFINER functions pin search_path, private storage buckets) | PASS | 3 SQL file(s) checked |

## All 147 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | not relevant: Netlify CDN + serverless functions, no own servers to balance |
| 2 | Rate Limiting | auto: PASS |
| 3 | Environment Variables | done: server secrets only from process.env (SUPABASE_*, WA_*, TURNSTILE_SECRET_KEY, BILLING_ADMIN_KEY), set by Akhil in Netlify; gitleaks in CI |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | done: owner = 36-hex dashboard key sent as `Authorization: Bearer` (leads.js, inbox.js; never in the URL, test in hardening.test.js); admin = BILLING_ADMIN_KEY compared with timingSafeEqual; customers need no login |
| 6 | Authorization | done: every read/write is filtered by the client found from the key; admin routes need the admin key. A131 (9 Dec): Supabase Auth roles owner / staff / kalpa_admin with RLS read policies by client_id (staff: inbox + calendar only, no billing); tested in supabase/test.sql |
| 7 | Input Validation | done: chat/webhook inputs typed and length-capped (automatic input-cap rows, hardening.test.js) |
| 8 | HTTP Status Codes | done: 400 bad JSON/contact, 401 bad key, 404 other client's chat, 429 rate limit (webhook.test.js) |
| 9 | Error Handling | done: try/catch in every function; customer gets a fixed reply (core/fallback.js); DB errors never carry customer text into logs (hardening.test.js) |
| 10 | Automated Testing | done: `bash 01-botbhai/botbhai/tools/test-all.sh` (engine, functions, schema, screens) in quality.yml |
| 11 | Database Indexing | done: indexes on leads, messages, sessions inbox, bookings slot, rate_hits, invoices, audit_log (schema.sql) |
| 12 | Database Migrations | done: schema.sql is idempotent (applied twice in supabase/test.sh) and carries its own migrations (migrate_client_secrets) |
| 13 | Backups | built 21 Nov (A310): nightly age-encrypted pg_dump, 7-day artifact, `.github/workflows/db-backup.yml`, tests `00-hq/backups/test.sh`; live after C93 secrets |
| 14 | Caching | not relevant: replies are per person and live; static files cached by the Netlify CDN |
| 15 | CDNs | done: Netlify CDN serves every static page |
| 16 | Logging | done: console.error with a short tag on every failure path → Netlify function log |
| 17 | Monitoring | done (A312, 21 Nov): logs + failure alerts to Akhil's private Telegram via `_opsalert.js`/`lib/opsalert.cjs`; live once OPS_ALERT_BOT_TOKEN + OPS_ALERT_CHAT_ID are set (C95); answer quality checked by botbhai-depth-live.yml |
| 18 | Timeouts | auto: PASS |
| 19 | Exponential Backoff | not relevant: Meta retries webhooks itself and the processed table dedupes; DB calls have 10 s timeouts and fail to the fixed reply |
| 20 | Idempotency | done: processed(wamid) handles each WhatsApp message once (_lib.js); invoice number + row in one transaction |
| 21 | Circuit Breakers | done: AI model chain skips a failed model and ends in a fixed reply (core/fallback.js, models.json) |
| 22 | Reverse Proxies | not relevant: Netlify's edge is the reverse proxy |
| 23 | API Gateways | not relevant: a few functions behind Netlify; each checks its own key/signature and rate |
| 24 | Docker | not relevant: serverless functions, no containers |
| 25 | CI/CD | done: `.github/workflows/quality.yml` runs gitleaks, actionlint and this world's tests on every push; deploys only after Akhil's go (rule 9) |
| 26 | Message Queues | not relevant: small volumes; scheduled functions do the background work |
| 27 | HTTPS / TLS | done: Netlify HTTPS + HSTS header (automatic rows) |
| 28 | Session Management | done: no server sessions; the owner key stays on that phone (inbox page wipes it from the address bar); rotate_dashboard_token() ends a leaked link (A221) |
| 29 | Two-Factor Authentication | not relevant: no passwords; owner access is a revocable secret link |
| 30 | SQL Injection | done: no SQL strings in functions; PostgREST values URL-encoded (L.enc); SQL functions take parameters |
| 31 | XSS (Cross-Site Scripting) | done: automatic XSS rows PASS + strict CSP on owner pages (A220) |
| 32 | CSRF | not relevant: no cookies; private APIs need a Bearer header and send no CORS header to other sites |
| 33 | Dependency Vulnerabilities | done: no npm lockfile in this world today; `00-hq/tools/dep_audit.py` in quality.yml audits any package-lock.json on every push, high/critical fails (A311) |
| 34 | Principle of Least Privilege | done: anon/authenticated get nothing (RLS on, no policies, execute revoked); Meta tokens readable only through client_token() by service_role |
| 35 | Race Conditions | done: book_slot() books in one locked statement; invoice numbers via counter upsert (40 parallel invoices test in supabase/test.sh) |
| 36 | Connection Pooling | not relevant: functions talk to Supabase over HTTP (PostgREST pools the connections) |
| 37 | Database Normalization | done: clients, sessions, leads, messages, bookings, invoices in their own tables keyed by client_id |
| 38 | Soft Deletes | done: a client is switched off (active=false), invoices are voided never deleted (on delete restrict); every delete/switch-off lands in audit_log (A221) |
| 39 | Data Validation on the Server | done: DB checks (niche list, invoice number pattern, total > 0, unique numbers) on top of function checks |
| 40 | File Upload Security | not relevant: customers send no files to our storage |
| 41 | Webhooks | done: Meta webhooks checked with x-hub-signature-256 + timingSafeEqual, verify token on subscribe, deduped (webhook.test.js); ALLOW_UNSIGNED is ignored on any deployed function (`_lib.unsignedAllowed`, hardening.test.js, 17 Dec 2026) |
| 42 | Background Jobs | done: scheduled Netlify functions (netlify.toml) |
| 43 | Cron Jobs | done: schedules in netlify.toml, times in UTC with the IST time noted |
| 44 | Cache Invalidation | not relevant: no server cache; static files change with each deploy |
| 45 | Read Replicas | not relevant: one small Supabase database |
| 46 | Horizontal vs Vertical Scaling | not relevant: serverless, scales per request |
| 47 | Stateless Services | done: functions keep no state between calls; state lives in Supabase tables |
| 48 | Health Checks | missing: post-deploy smoke of the live URL is A227 |
| 49 | Graceful Shutdown | not relevant: serverless; the platform ends each call |
| 50 | Alerting | done (A312, 21 Nov): every function catch sends one line (app · function · kind · IST time), max 1 per kind per hour across copies (Supabase claim); test `core/functions/opsalert.test.js` 8 checks; off until C95 env is set |
| 51 | Distributed Tracing | not relevant: one hop (function → Supabase / Meta) |
| 52 | Structured Logging | not relevant at this size: one tagged console.error line per failure |
| 53 | Error Tracking | done (A312): same as 50; alert holds no message text, names or numbers (test checks it) |
| 54 | Uptime Monitoring | missing: live uptime check is A227 |
| 55 | Feature Flags | done: per-client config switches (ads_autopilot, inbox_hold_hours) and BOTBHAI_DEMO |
| 56 | Staging Environments | done: Netlify deploy previews + tests on fakes; nothing live without Akhil's go (rule 9) |
| 57 | Infrastructure as Code | done: netlify.toml (headers, schedules) and the SQL schema are in git |
| 58 | Code Review | done: egm-review / ponytail-review before ticks (CLAUDE.md) + CI |
| 59 | Branching Strategies | done: small commits to main, CI on every push (two-lane rules in 00-hq/TEAM.md) |
| 60 | Semantic Versioning | not relevant: no published package or outside API users |
| 61 | API Versioning | not relevant: our own pages are the only callers |
| 62 | API Documentation | done: each function file starts with its API contract (leads.js, inbox.js, billing.js) |
| 63 | Unit vs Integration vs End-to-End Tests | done: unit (engine, slots), function tests on fakes (webhook/hardening), schema tests on Postgres, 390 px screens |
| 64 | Load Testing | missing: load test on a preview deploy is A313 |
| 65 | Debugging | done: fakes reproduce Meta and Supabase replies; systematic-debugging skill on failures |
| 66 | Profiling | not relevant: small short-lived functions, nothing measured slow |
| 67 | Time Zones | done: bookings and invoice dates in IST (Asia/Kolkata defaults in schema.sql) |
| 68 | Character Encoding | done: UTF-8 end to end; 5 languages incl. Telugu and Hindi script tested (lang.test.js, chat-lang.test.js) |
| 69 | Concurrency | done: same as 35 (locked slot booking, single-statement counters) |
| 70 | Async / Await | done: async/await throughout; fire-and-forget calls end in .catch |
| 71 | Memory Leaks | not relevant: short-lived functions |
| 72 | Cost Monitoring | done: free tiers only; Netlify deploys counted by 00-hq/tools/deploy_budget.py |
| 73 | Disaster Recovery | built 21 Nov (A310): monthly restore check (row counts + grants + schema tests) and disaster-day steps in `00-hq/backups/README.md`; first real run after C93 |
| 74 | Data Privacy (GDPR) | done: marketing only with marketing_opt_in (DPDP + WhatsApp policy); Meta tokens in Vault; daily scheduled `housekeeping.js` deletes what the data-retention page promises (messages 180 d, bot errors 30 d, fee records 13 mo, access logs 1 y; housekeeping.test.js); privacy-notice line under the website chat (test_offer.py) (17 Dec 2026) |
| 75 | Accessibility | done: 390 px light/dark tap tests + design/ux-check.md; website widget has aria-expanded/controls, focus in and back, Escape closes (web/widget.test.js, 17 Dec 2026) |
| 76 | Mobile Responsiveness | done: 390 px tap sweep before ticks (rule 5) |
| 77 | Performance Budgets | auto: PASS |
| 78 | Technical Debt | done: open gaps are roadmap items (this table points to them) |
| 79 | Reading Documentation | done: rule 8: provider page + second source before advice |
| 80 | Reading Error Messages | done: errors carry a short tag; tests assert on messages |
| 81 | Content Security Policy | auto: PASS |
| 82 | Security Headers | auto: PASS |
| 83 | Clickjacking | auto: PASS |
| 84 | SSRF | not relevant: the server fetches only fixed hosts (Supabase, graph.facebook.com, Meta's media URL from the Graph reply); never a user-typed URL |
| 85 | Open Redirects | not relevant: no endpoint redirects to a URL from the request |
| 86 | Path Traversal | not relevant: no file paths taken from input |
| 87 | Command Injection | not relevant: no shell commands run |
| 88 | Mass Assignment | done: functions build each DB row field by field; no request body is spread into a row |
| 89 | IDOR | done: inbox/leads read only the key's client_id; another salon's key gets 404 for this chat (webhook.test.js, A221) |
| 90 | Brute Force Protection | done: rate_hit() per IP on inbox, leads (moved from an in-memory map 17 Dec 2026, hardening.test.js), billing and chat; Cloudflare Turnstile on website bookings |
| 91 | Account Lockout | not relevant: no passwords; a 144-bit key can't be guessed and guesses are rate-limited |
| 92 | Password Reset Flows | not relevant: no passwords; a lost or leaked link is replaced with rotate_dashboard_token() |
| 93 | Magic Links | not relevant: no email logins |
| 94 | Passkeys | not relevant: no passwords to replace |
| 95 | Single Sign-On (SSO) | not relevant: single-owner small-business accounts |
| 96 | Role-Based Access Control | done: two roles: salon owner (dashboard key) and Akhil (BILLING_ADMIN_KEY); customers are anonymous |
| 97 | Row-Level Security | done: RLS on every table with no policies, so the public key reads nothing (schema.sql) |
| 98 | API Keys | done: one dashboard key per client, one admin key, Meta tokens per client in Vault |
| 99 | Token Expiration and Refresh | done: owner keys don't expire by time (owners would lose the inbox); they rotate on demand with rotate_dashboard_token() (A221); Akhil's master admin key is kept in sessionStorage only, gone when the tab closes (billing.test.js, 17 Dec 2026) |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | not relevant: no cookies |
| 101 | Secret Rotation | done: rotate_dashboard_token() (A221, tested; since A131 only the key's SHA-256 is stored and revoke_dashboard_key() kills a link without a new one); Meta tokens replaced with set_client_token in the SQL editor; Netlify env keys replaced by Akhil |
| 102 | Audit Logs | done: append-only audit_log for client create/delete, key rotation, on/off, number changes and invoice changes; never stores a token (A221, supabase/test.sql) |
| 103 | Encryption at Rest | done: Meta tokens in Supabase Vault (encrypted); Supabase disk encryption not checked today (unverified) |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | done: tokens Vault-encrypted (must be sent to Meta, so not hashed); keys compared with timingSafeEqual |
| 106 | Salting | not relevant: no passwords stored by us |
| 107 | Penetration Testing | missing: OWASP ZAP baseline scan on a preview deploy is A313 |
| 108 | Multiple Servers / Redundancy | partly: web + functions on Netlify CDN/serverless; Supabase free tier is one region with no replica (paid only); covered by backups (check 13); voice agent is one process |
| 109 | Auto Scaling | platform: Netlify functions scale per request; Supabase free has a fixed size |
| 110 | Sharding | not relevant at this size: one shared schema keyed by client_id; revisit above ~10 lakh rows |
| 111 | Pagination + Limits | done 20 Nov 2026: scheduled jobs read every client/booking page by page (dbAll, 500 per page, 20,000 cap); single-row lookups use limit=1; owner screens capped (200–5,000); test core/functions/paging.test.js (1,203 clients) |
| 112 | Failover | done: AI replies fall back to the next free model, then to the fixed menu reply (core/fallback.js, aifallback.test.js); database calls time out after 10 s (20 Nov) |
| 113 | Graceful Degradation | done: owner screens catch failed calls and keep working (eng_check 113); the WhatsApp bot answers from the fixed menu when AI is down |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | done: a due invoice tells a salon that already paid to send its UPI reference and not pay again; marking paid sends a 'Payment received' message with the invoice as receipt, and a second tap changes nothing (billing.test.js, 17 Dec 2026) |
| 118 | Delete Account and Data | done: admin action `erase` (one customer, or a paused salon's customers), audit-logged first, invoices kept (admin.test.js, 17 Dec 2026); processor agreement + data-retention page |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | done: Cloudflare Turnstile before a booking (chat.js) |
| 123 | Private Storage Buckets | done: no public bucket (eng_check database row) |
| 124 | HTTP/2 Rapid Reset (CVE-2023-44487) | manual |
| 125 | Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") | manual |
| 126 | SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) | manual |
| 127 | nOAuth email spoof (Descope, Jun 2023) | manual |
| 128 | GraphQL aliases and batching | manual |
| 129 | 2FA / one-time code replay (RFC 6238 §5.2) | manual |
| 130 | ReDoS (catastrophic backtracking) | manual |
| 131 | JWT algorithm confusion (alg none, RS256→HS256) | manual |
| 132 | HTTP request smuggling | manual |
| 133 | Web cache poisoning | manual |
| 134 | Spoofed IP header | manual |
| 135 | Views bypass RLS (Supabase linter 0010) | manual |
| 136 | Math.random tokens | manual |
| 137 | Timing attack on secret comparison | manual |
| 138 | Padding oracle | manual |
| 139 | Prototype pollution | manual |
| 140 | Server-side template injection | manual |
| 141 | XXE file read | manual |
| 142 | WebSocket hijacking (CWE-1385) | manual |
| 143 | Unicode username takeover (Spotify, 2013) | manual |
| 144 | Nothing Internal in a Deploy | manual |
| 145 | Clone Test | manual |
| 146 | Owner Admin Page | partly done: admin console A132 + A541 (joined date, newest bill, search); last sign-in + sign-in help → A543 |
| 147 | Feature Off Switch Without a Deploy | missing: A542 (per-salon pause only) |

## Webhook door (A245, `botbhai/webhook-door/`, 14 Nov 2026)
Test: `node 01-botbhai/botbhai/webhook-door/test.mjs` (55 checks since 23 Dec 2026, also in `test-all.sh`).
| Item | Status |
|---|---|
| Webhook signature check | done: HMAC-SHA256 `X-Hub-Signature-256` on raw body, Telegram secret token, constant-time compare; forged/tampered/missing → 401 |
| Rate limiting | done: per-IP per-route window (Workers rate-limit binding when bound) → 429 before any work |
| Input validation / size cap | done: 256 KB cap → 413; handshake challenge only `[0-9A-Za-z_-]`; https-only forward URL |
| Timeouts / retries | done: 10 s forward timeout; upstream failure → 502 so Meta/Telegram retry |
| Secrets | done: Cloudflare secrets only; missing → 500 "not configured", nothing leaked |
| Logging | done: JSON event lines, no bodies, tokens or phone numbers |
| Kill switch / go gate | done: `DOOR_OPEN` must be "true" (default "false") → else 503 |
| Security headers | done: nosniff, no-store; no HTML served (not relevant: CSP/clickjacking) |
| 404 / 405 | done |
| Auth to the Space | done: `Authorization: Bearer HF_TOKEN` to the private Space |

## A242 engine flow: front-desk watchdog (`00-hq/agent-engine/flows/b1-frontdesk-watchdog.json`, 20 Nov 2026)
| Check | Status |
|---|---|
| Input validation | done: rows with bad ids, contacts, dates or future clocks skipped (`test_b1_frontdesk_watchdog.js`) |
| Output escaping | done: business names HTML-escaped, bidi/control chars stripped, 60 chars max |
| Personal data (DPDP) | done: never reads message text or bot state; phones masked to last 4; alerts only to Akhil's private chat |
| Timeouts / retries | done: 10 s timeout, 3 tries, 5 s apart on each GET |
| Outage handling | done: Supabase error → one warning per 6 h, no crash |
| Spam control | done: one alert per chat per customer message per level; 10 lines max; dedupe keys pruned after 3 days |
| Secrets | done: none in the file (test checks); key lives in the n8n credential Akhil sets |
| Public surface | done: schedule trigger only, `active: false`, GET only, no webhook |
| Go gate | waits A241 / C79 (engine up) and Akhil's "go" |

## A136 activity feed (`core/functions/activity.js`, 9 Dec 2026)
| Check | Status |
|---|---|
| Auth | done: per-agent keys (`kla_` + 40 hex, SHA-256 only, admin-issued, revocable); owner = dashboard key; admin = BILLING_ADMIN_KEY or admin login; owner key on admin actions → 403 |
| Authorisation | done: every query filtered by client_id; owner can only decide own cards; agent can mark posted only when status = approved (409 otherwise); paused salon → its agents 401 |
| Input validation | done: 4 KB body cap, JSON object only, ref regex, title/body cleaned + capped, id digits only, cursor ISO only; DB checks repeat the limits |
| Rate limits | done: 120/min per IP, 300/h per agent |
| Idempotency | done: unique (client, agent, ref); same ask again returns the same card; decide/done are conditional updates (once) |
| Logging / audit | done: audit_log rows for key issue/revoke and every OK/No; errors log message only |
| Pagination | done: 30 per page + cursor |
| Graceful degradation | done: DB error → 503 "try again in a minute"; push failure never blocks the ask |
| Data retention | done: housekeeping line deletes rows after 13 months |
| Tests | `core/functions/activity.test.js`, `tools/test_activity_feed.py` (in test-all.sh) |

## Salon booking hardening (23 Dec 2026, branch b1/botbhai-salon-booking)
Files: `core/{guard,spelling,tz,reminderflow}.js`, `core/functions/salonturn.js`, changes in `core/slots.js`, `core/engine.js` (no new lines), `core/functions/{whatsapp,reminders,leads,_lib,admin}.js`, `webhook-door/worker.js`, `supabase/schema.sql`, `setups/salon/templates.json`, `web/dashboard.{html,js}`.
Tests: `core/slots.tz.test.js` (12), `core/spelling.test.js` (7, incl. 42 fixture messages), `core/guard.test.js` (14), `core/functions/salon.test.js` (11, through the real webhook), `webhook-door/test.mjs` (+18), `supabase/test.sql` + `test.sh` (book_interval cases, 20-way overlap race on real Postgres 16). All in `test-all.sh`.
| Item | Status |
|---|---|
| Webhook signature | done: HMAC-SHA256 on the raw body, constant time (door + function); the door now passes Meta's signature on so the backend can check it again |
| Idempotency | done: door acknowledges a repeated message id within 10 min without forwarding; `processed` table stays the cross-machine guarantee; reminder taps carry a booking ref, a stale tap changes nothing |
| Fast 200 / retries / backoff | done when the QUEUE binding exists: 200 at once, consumer retries 5 s → 5 min, dead-letter queue after 10; without it the inline path is unchanged (10 s timeout, 502 → Meta retries). Queue not created yet (Akhil's Cloudflare account) |
| Race conditions | done: `book_interval()` takes one advisory lock per salon-day (book_slot now uses the same lock), checks the peak of overlapping minutes and the stylist; proven with 20 parallel overlapping bookings on 3 chairs → exactly 3 |
| Input validation | done: zone names validated against Intl (bad → IST); buffers clamped 0–240 min; reminder payload regex `R1:(confirm|reschedule|cancel):[0-9a-f]{8}`; status ids regex; customer text capped at 2,000 chars before matching |
| ReDoS | done: `redos_check.mjs` 0 FAIL; 2 new polynomial WARNs, both on capped inputs (2,000-char message, config URL) |
| Prompt injection / outside text is data | done: hand-over, upset and STOP words are matched before any model; customer text never reaches a prompt from these files |
| Consent (WhatsApp policy, DPDP) | done: opt-in notice in the customer's language on every booking + `consents` row with the exact words; STOP (and "messages vaddu", "band karo", ఆపండి, बंद करो) → revoked row, reminders skip that contact |
| 24-hour window | done: reminders are approved templates (allowed outside the window); free-form text only answers an inbound message; inbox and owner alerts already enforce the window |
| Time zones | done: any IANA zone with daylight saving, IST default; reminder timing uses the salon's zone |
| Logging | done: no message bodies or numbers added to logs; errors log 80 chars max |
| Data retention / erase | partial: erase-on-request now deletes `reminder_log`; `consents` kept as proof (legal read needed); `reminder_log` not yet in the daily clean-up because the privacy page must list it first (legal read) |
| UI (owner view) | partial: one text line in the dashboard report (reminder results), same styles; 390 px tap test not run locally (no Chromium in this sandbox); CI runs `test_dashboard_ui.py` |
| Graceful degradation | done: transcript, consent and reminder-log writes never block a reply; a queue failure falls back to forwarding now |
| Not done | waitlist offers for freed slots (owner is told the slot is free; the bot offers it to new chats); Tenglish/Hinglish templates may be refused by Meta under `en` |
