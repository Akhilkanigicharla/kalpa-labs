# Engineering checks: qr

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (147) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py qr --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Security Headers: Strict-Transport-Security | PASS | in 08-microapps/qr/netlify.toml |
| Security Headers: X-Content-Type-Options | PASS | in 08-microapps/qr/netlify.toml |
| Security Headers: Referrer-Policy | PASS | in 08-microapps/qr/netlify.toml |
| Security Headers: Permissions-Policy | PASS | in 08-microapps/qr/netlify.toml |
| Content Security Policy | PASS | default-src 'self'; script-src 'self'; style-src 'self'; img |
| Clickjacking | PASS | frame-ancestors / X-Frame-Options |
| Inline JS vs CSP | PASS | none |
| Inline on*= handlers | PASS |  |
| Custom 404 page | PASS |  |
| target=_blank has rel=noopener | PASS |  |
| Encryption in Transit (no http:// links) | PASS |  |
| Secrets Management (no keys in browser code) | PASS |  |
| XSS sinks (innerHTML/eval with variables) | PASS |  |
| Rate Limiting: 08-microapps/qr/worker/src/index.js | PASS | no limit |
| Input caps: 08-microapps/qr/worker/src/index.js | PASS | no input length cap |
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | no AI calls |
| Graceful Degradation (browser fetch failures are caught) | PASS | 2 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 18 KB |
| Timeouts (every server fetch() call has signal: AbortSignal.timeout) | PASS | 12 server file(s) checked per call |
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

## All 147 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | not relevant: Cloudflare Workers run every request at the nearest edge; no servers of ours |
| 2 | Rate Limiting | done (Pro): per account (600 reads, 60 writes an hour, 5 bulk a day) and per daily-hashed address (5 sign-ups, 10 reports, 30 wrong keys an hour) in worker/src/limits.js, 429 + Retry-After; tested |
| 3 | Environment Variables | done (Pro): wrangler.toml [vars] (APP_ORIGIN, SHORT_ORIGIN, UNLOCK_URL, FREE_CODES, BLOCKED_HOSTS); ADMIN_TOKEN only as a Worker secret |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | auto: PASS |
| 6 | Authorization | done (Pro): every code query is scoped by account_id (own()); other accounts get 404; admin routes need ADMIN_TOKEN (constant-time compare, 404 otherwise); tested |
| 7 | Input Validation | done: payload.js validates every field (http(s)-only links, UPI ID pattern, amount range, Wi-Fi length, phone); unit-tested with hostile input |
| 8 | HTTP Status Codes | done: static host returns 200/404; custom 404.html |
| 9 | Error Handling | done: try/catch around storage and QR overflow; errors shown in place in the user's language |
| 10 | Automated Testing | done: `npm test` (node --test) in quality.yml (A448); `npm run test:browser` = 390 px Chromium decode test, run before ticks |
| 11 | Database Indexing | done (Pro): unique slug, codes(account_id, created_at), events(code_id, at), scans primary key (code_id, day, country, device) |
| 12 | Database Migrations | done (Pro): schema.sql is only CREATE ... IF NOT EXISTS (safe to re-run on deploy); changes stay additive (runbook) |
| 13 | Backups | done (Pro): D1 Time Travel (7 days free) + nightly qr-backup.yml export with a restore test, kept in R2 or age-encrypted (waits on secrets) |
| 14 | Caching | done: browser HTTP cache of our own static files; no service worker in v1 |
| 15 | CDNs | done: Netlify's CDN when deployed (netlify.toml); not live yet |
| 16 | Logging | done (Pro): one JSON line per event (worker/src/http.js log), never a key, IP or user agent |
| 17 | Monitoring | missing until live: /api/health ready for an uptime check; wire it after Akhil's deploy go (runbook) |
| 18 | Timeouts | auto: PASS |
| 19 | Exponential Backoff | done (Pro): the dashboard retries reads twice with growing waits (400 ms, 800 ms); writes are never retried by themselves |
| 20 | Idempotency | done (Pro): writes are not auto-retried; Pro claim is idempotent per payment id (same account twice = same result, another account = 409) |
| 21 | Circuit Breakers | not relevant: the one outside call (checkout unlock check) has an 8 s time limit and fails calm (503) |
| 22 | Reverse Proxies | not relevant: static page, no server, database or accounts |
| 23 | API Gateways | not relevant: static page, no server, database or accounts |
| 24 | Docker | not relevant: static files |
| 25 | CI/CD | done: quality.yml runs `npm test` + eng_check on every push (A448) |
| 26 | Message Queues | not relevant: static page, no server, database or accounts |
| 27 | HTTPS / TLS | done: HSTS + upgrade-insecure-requests in netlify.toml |
| 28 | Session Management | not relevant: no accounts or logins |
| 29 | Two-Factor Authentication | not relevant: no accounts or logins |
| 30 | SQL Injection | done (Pro): every D1 query uses bound ?N parameters; cursor is pattern-checked before use; tested with ' OR 1=1 |
| 31 | XSS (Cross-Site Scripting) | done: strict CSP (no inline script); result shown as <img> data URL + textContent, never innerHTML; SVG title escaped (tested) |
| 32 | CSRF | done (Pro): API uses Authorization: Bearer keys (no cookies), CORS only for APP_ORIGIN; the report form only adds a report (rate-limited) |
| 33 | Dependency Vulnerabilities | done: one vendored MIT runtime file (qrcode-generator 2.0.4); jsqr is test-only |
| 34 | Principle of Least Privilege | done: Permissions-Policy turns off unused device APIs; CSP blocks outside requests |
| 35 | Race Conditions | done (Pro): free limit re-checked inside the INSERT (parallel creates can't pass 3; tested); account delete and bulk are single D1 batches (transactions) |
| 36 | Connection Pooling | not relevant: static page, no server, database or accounts |
| 37 | Database Normalization | not relevant: static page, no server, database or accounts |
| 38 | Soft Deletes | not relevant: deletes are real deletes on purpose (delete my data); deleted short names are kept in `retired` so they can never be re-used |
| 39 | Data Validation on the Server | done (Pro): validate.js on the server (scheme allow-list, no credentials, no private/loop/blocked hosts, UPI shape, 2,048 chars, labels cleaned to 80 code points); 9 unit tests + route tests |
| 40 | File Upload Security | done (Pro): bulk CSV is read in the browser (1 MB cap, 500 rows) and sent as JSON rows; nothing is stored as a file |
| 41 | Webhooks | not relevant: static page, no server, database or accounts |
| 42 | Background Jobs | done (Pro): scan counting runs in ctx.waitUntil so the redirect never waits for it |
| 43 | Cron Jobs | done (Pro): daily Worker cron clears old rate-limit rows; nightly re-scan and backup in GitHub Actions |
| 44 | Cache Invalidation | not relevant: no service worker; static files only |
| 45 | Read Replicas | not relevant: static page, no server, database or accounts |
| 46 | Horizontal vs Vertical Scaling | not relevant: static page, no server, database or accounts (CDN serves static files) |
| 47 | Stateless Services | done (Pro): the Worker keeps no state in memory; everything is in D1 |
| 48 | Health Checks | done (Pro): GET /api/health |
| 49 | Graceful Shutdown | not relevant: static page, no server, database or accounts |
| 50 | Alerting | missing until live: alerts on /api/health and the nightly workflows after go (runbook) |
| 51 | Distributed Tracing | not relevant: static page, no server, database or accounts |
| 52 | Structured Logging | not relevant: static page, no server, database or accounts |
| 53 | Error Tracking | done (Pro): Worker errors logged as JSON (Cloudflare logs); customers see a calm 500 that leaks nothing (tested) |
| 54 | Uptime Monitoring | missing until live (runbook: point the uptime check at /api/health) |
| 55 | Feature Flags | not relevant: prototype, one version |
| 56 | Staging Environments | done: local http.server + tests today; Netlify deploy previews when deployed |
| 57 | Infrastructure as Code | done: netlify.toml holds headers and publish settings |
| 58 | Code Review | done: ponytail-review / eng_check before ticks |
| 59 | Branching Strategies | done: main + lane claims (00-hq/TEAM.md) |
| 60 | Semantic Versioning | done: package.json version |
| 61 | API Versioning | done (Pro): routes live under /api; additive changes only |
| 62 | API Documentation | done (Pro): routes listed in worker/src/index.js and the runbook 00-hq/brain/runbooks/kalpa-qr.md |
| 63 | Unit vs Integration vs End-to-End Tests | done: unit + round-trip decode (jsQR) + 390 px end-to-end decode of screen image and downloaded PNG |
| 64 | Load Testing | missing: load test of the redirect path after deploy (free plan ceilings written in the runbook) |
| 65 | Debugging | done: pure logic in testable modules |
| 66 | Profiling | done: no build; page + vendored encoder are small static files (eng_check budget PASS) |
| 67 | Time Zones | done (Pro): times stored as UTC ms; scan days are UTC dates; the dashboard shows dates in the reader's locale |
| 68 | Character Encoding | done: UTF-8 meta and UTF-8 QR byte mode; Telugu/Hindi/emoji round-trip tested |
| 69 | Concurrency | done: one user per device; no shared state |
| 70 | Async / Await | done: canvas.toBlob callback + img.decode wrapped; no network calls |
| 71 | Memory Leaks | done: every object URL revoked before the next code is made |
| 72 | Cost Monitoring | done: static hosting on free tier; Netlify credit budget tool (A222) |
| 73 | Disaster Recovery | done (Pro): runbook rollback (wrangler rollback / git revert + redeploy), Time Travel and dump restore |
| 74 | Data Privacy (GDPR) | done: the free maker sends nothing (meta CSP connect-src 'none'); Pro stores no IP, user agent, email or name; key stored only as SHA-256; scan counts by country + device class only; delete account removes everything |
| 75 | Accessibility | done 8 Dec: test_axe.py (axe-core 4.10.3) at 390 px light + dark on app (UPI, Wi-Fi, error states), privacy, 404 → 0 serious/critical |
| 76 | Mobile Responsiveness | done: tap sweep PASS at 390 px light + dark (8 Dec) + browser test |
| 77 | Performance Budgets | auto: PASS |
| 78 | Technical Debt | done: open work in ROADMAP.md (A448) and qr/README.md (dynamic codes v1.1, bulk CSV) |
| 79 | Reading Documentation | done: NPCI UPI link format and ZXing Wi-Fi format; MDN for canvas/Blob |
| 80 | Reading Error Messages | done: errors shown in plain words |
| 81 | Content Security Policy | auto: PASS |
| 82 | Security Headers | auto: PASS |
| 83 | Clickjacking | auto: PASS |
| 84 | SSRF | done (Pro): the Worker never fetches a code's target; the only outside call goes to the fixed UNLOCK_URL |
| 85 | Open Redirects | done (Pro): redirects only to the owner's own validated target; http(s)/upi/tel/mailto allow-list, no loops to our short links, blocked/flagged hosts get the check page; 7-day check page after every re-point |
| 86 | Path Traversal | not relevant: static page, no server, database or accounts |
| 87 | Command Injection | not relevant: static page, no server, database or accounts |
| 88 | Mass Assignment | done (Pro): request bodies read into a null-prototype object and only named fields used; tested with __proto__ |
| 89 | IDOR | done (Pro): ids are looked up together with account_id; tested across two accounts |
| 90 | Brute Force Protection | done (Pro): keys are 190-bit random (not guessable); wrong keys limited to 30 an hour per address; sign-ups 5 an hour |
| 91 | Account Lockout | not relevant: no passwords to guess (random keys); wrong-key tries are rate limited instead |
| 92 | Password Reset Flows | not relevant: keys can't be reset by design (said clearly when the key is made; download + copy offered) |
| 93 | Magic Links | not relevant: no accounts or logins |
| 94 | Passkeys | not relevant: no accounts or logins |
| 95 | Single Sign-On (SSO) | not relevant: no accounts or logins |
| 96 | Role-Based Access Control | done (Pro): two roles only: account owner (key) and service owner (ADMIN_TOKEN) |
| 97 | Row-Level Security | not relevant: D1 has no RLS; every query is scoped by account_id in code and tested |
| 98 | API Keys | done (Pro): account keys kq_ + 32 letters from crypto.getRandomValues, stored as SHA-256 only |
| 99 | Token Expiration and Refresh | not relevant: keys don't expire (like a house key); delete account ends them |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | not relevant: no cookies |
| 101 | Secret Rotation | done (Pro): ADMIN_TOKEN rotates by `wrangler secret put` + updating the QR_ADMIN_TOKEN repo secret (runbook) |
| 102 | Audit Logs | done (Pro): events table records create, re-point, rename, switch-off and switch-on per code; owners see it in History |
| 103 | Encryption at Rest | done (Pro): D1 encrypts data at rest (Cloudflare); keys are stored only as hashes |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | done (Pro): account keys hashed (SHA-256), never encrypted or stored |
| 106 | Salting | not relevant: high-entropy random keys don't need a salt (no dictionary to pre-compute) |
| 107 | Penetration Testing | missing until live: A205 scan on the live Worker and dashboard after go |
| 108 | Multiple Servers / Redundancy | done when deployed: Netlify CDN edge copies |
| 109 | Auto Scaling | not relevant: static page, no server, database or accounts (CDN) |
| 110 | Sharding | not relevant: static page, no server, database or accounts |
| 111 | Pagination + Limits | auto: PASS |
| 112 | Failover | auto: PASS |
| 113 | Graceful Degradation | auto: PASS |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | done (Pro): payment lives on the shared checkout; the unlock is claimed again from this browser or restored by payment ID (PAYMENTS.md case 2) |
| 118 | Delete Account and Data | done (Pro): Delete account (type DELETE + confirm) removes codes, scans, history, passes and the key in one transaction; tested |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | done (Pro): the report form is rate limited (10 an hour per address) and only adds a row; no bot check page (scanners are phones) |
| 123 | Private Storage Buckets | not relevant: no storage buckets served publicly; backups go to a private R2 bucket or an encrypted artifact |
| 124 | HTTP/2 Rapid Reset (CVE-2023-44487) | not relevant: HTTP/2 is terminated by Cloudflare's edge, which carries the Rapid Reset fix |
| 125 | Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") | not relevant: no passwords or bcrypt; keys are fixed-length |
| 126 | SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) | not relevant: no SAML |
| 127 | nOAuth email spoof (Descope, Jun 2023) | not relevant: no email or OAuth sign-in |
| 128 | GraphQL aliases and batching | not relevant: no GraphQL |
| 129 | 2FA / one-time code replay (RFC 6238 §5.2) | not relevant: no one-time codes |
| 130 | ReDoS (catastrophic backtracking) | done: redos_check.mjs 0 FAIL; one polynomial WARN (UPI pa= check in validate.js) runs only after the 2,048-character cap |
| 131 | JWT algorithm confusion (alg none, RS256→HS256) | not relevant: no JWTs |
| 132 | HTTP request smuggling | not relevant: Cloudflare edge parses HTTP; the Worker sees whole requests |
| 133 | Web cache poisoning | done (Pro): redirects and API answers are Cache-Control no-store/private; nothing cached by key or header |
| 134 | Spoofed IP header | done (Pro): only CF-Connecting-IP (set by Cloudflare) is used, and only hashed for rate limits |
| 135 | Views bypass RLS (Supabase linter 0010) | not relevant: no database views |
| 136 | Math.random tokens | done (Pro): ids, slugs and keys from crypto.getRandomValues with rejection sampling (worker/src/ids.js) |
| 137 | Timing attack on secret comparison | done (Pro): ADMIN_TOKEN compared in constant time (worker/src/admin.js); keys looked up by hash |
| 138 | Padding oracle | not relevant: no encryption done by us |
| 139 | Prototype pollution | done (Pro): JSON bodies go into Object.create(null); tested |
| 140 | Server-side template injection | done (Pro): pages are fixed templates with every value escaped (esc()); no template engine |
| 141 | XXE file read | not relevant: no XML parsing |
| 142 | WebSocket hijacking (CWE-1385) | not relevant: no WebSockets |
| 143 | Unicode username takeover (Spotify, 2013) | done (Pro): no user names; short names are lower-case ASCII only (cleanSlug) |
| 144 | Nothing Internal in a Deploy | done: Netlify answers 404 for /worker, /tools and /test; the Worker serves no source |
| 145 | Clone Test | not relevant: anyone can copy a static QR page; the Pro value is the hosted redirect + data |
| 146 | Owner Admin Page | done (Pro): owner tools are API routes behind ADMIN_TOKEN (reports, switch off/on, targets, flag) |
| 147 | Feature Off Switch Without a Deploy | done (Pro): a code is switched off with one admin call, no deploy; BLOCKED_HOSTS and PAYMENTS (dashboard) are config switches |
