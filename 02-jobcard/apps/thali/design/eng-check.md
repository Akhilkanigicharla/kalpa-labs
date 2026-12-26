# Engineering checks: thali

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (145) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py thali --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Security Headers: Strict-Transport-Security | PASS | in 02-jobcard/apps/thali/netlify.toml |
| Security Headers: X-Content-Type-Options | PASS | in 02-jobcard/apps/thali/netlify.toml |
| Security Headers: Referrer-Policy | PASS | in 02-jobcard/apps/thali/netlify.toml |
| Security Headers: Permissions-Policy | PASS | in 02-jobcard/apps/thali/netlify.toml |
| Content Security Policy | PASS | default-src 'self'; script-src 'self'; style-src 'self'; img |
| Clickjacking | PASS | frame-ancestors / X-Frame-Options |
| Inline JS vs CSP | PASS | none |
| Inline on*= handlers | PASS |  |
| Custom 404 page | PASS |  |
| target=_blank has rel=noopener | PASS |  |
| Encryption in Transit (no http:// links) | PASS |  |
| Secrets Management (no keys in browser code) | PASS |  |
| XSS sinks (innerHTML/eval with variables) | PASS |  |
| Rate Limiting: 02-jobcard/apps/thali/netlify/functions/parse.mjs | PASS | no limit |
| Input caps: 02-jobcard/apps/thali/netlify/functions/parse.mjs | PASS | no input length cap |
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | 1 file(s) call AI, all with fallback |
| Graceful Degradation (browser fetch failures are caught) | PASS | 1 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 36 KB |
| Timeouts (every server fetch() call has signal: AbortSignal.timeout) | PASS | 1 server file(s) checked per call |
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

## All 145 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | done when deployed: Netlify CDN for files; the function runs on Netlify's serverless pool |
| 2 | Rate Limiting | auto: PASS |
| 3 | Environment Variables | done: OPENROUTER_API_KEY, AI_MODELS, ALLOWED_ORIGINS only in Netlify env (Akhil sets them); none in code |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | auto: PASS |
| 6 | Authorization | not relevant: no accounts; Pro on a free trial is checked on the device only until payments (A701) |
| 7 | Input Validation | done: every form validated (validateProfile, makeEntry), imported backups sanitized, server validates body/text/image (validateBody); hostile-input tests |
| 8 | HTTP Status Codes | done: /api/parse returns 400/403/405/413/415/429/503 with a JSON error; static 404.html |
| 9 | Error Handling | done: storage, AI, speech and photo failures caught with plain-words toasts; AI failure returns an empty list and the app falls back to the food list |
| 10 | Automated Testing | done: `npm test` 22 tests (core, function with mocked fetch, n8n files) + `test/tap_sweep.py` |
| 11 | Database Indexing | not relevant: static PWA, no server, database or accounts |
| 12 | Database Migrations | not relevant: static PWA, no server, database or accounts |
| 13 | Backups | done: code in git; the diary never leaves the phone, so 'Save a copy' (JSON backup) + 'Restore a copy' is the user's backup |
| 14 | Caching | done: service worker / browser cache of our own files |
| 15 | CDNs | done: Netlify's CDN when deployed (netlify.toml); not live yet |
| 16 | Logging | done: the function logs nothing about meals or photos on purpose (privacy); Netlify keeps request status logs |
| 17 | Monitoring | missing until live: n8n/thali-health-check.json every 6 h → A334 |
| 18 | Timeouts | auto: PASS |
| 19 | Exponential Backoff | done: no retry storm; the function tries the next model once instead (failover), the browser never auto-retries |
| 20 | Idempotency | done: /api/parse is a pure read (no writes), safe to repeat |
| 21 | Circuit Breakers | done: per-request failover across 3 models; after all fail the reply is {items:[],fallback:true} |
| 22 | Reverse Proxies | done when deployed: Netlify edge in front of the function |
| 23 | API Gateways | not relevant: one function behind Netlify's own routing |
| 24 | Docker | not relevant: static files |
| 25 | CI/CD | done: quality.yml runs tests + eng_check on every push (A449) |
| 26 | Message Queues | not relevant: static PWA, no server, database or accounts |
| 27 | HTTPS / TLS | done: HSTS + upgrade-insecure-requests in netlify.toml |
| 28 | Session Management | not relevant: no accounts or logins |
| 29 | Two-Factor Authentication | not relevant: no accounts or logins |
| 30 | SQL Injection | not relevant: static PWA, no server, database or accounts |
| 31 | XSS (Cross-Site Scripting) | done: strict CSP (no inline script) + eng_check XSS-sink scan PASS |
| 32 | CSRF | done: /api/parse changes nothing (no state), checks Origin against ALLOWED_ORIGINS and needs application/json |
| 33 | Dependency Vulnerabilities | done: no runtime dependencies (vanilla JS); the function uses only built-in fetch |
| 34 | Principle of Least Privilege | done: microphone only on Speak tap, camera only on Photo tap; CSP connect-src 'self'; the function key can only call OpenRouter |
| 35 | Race Conditions | done: single-user, single-tab, synchronous state |
| 36 | Connection Pooling | not relevant: static PWA, no server, database or accounts |
| 37 | Database Normalization | not relevant: static PWA, no server, database or accounts |
| 38 | Soft Deletes | not relevant: static PWA, no server, database or accounts |
| 39 | Data Validation on the Server | done: validateBody + cleanItems on the server; the browser re-validates every AI item (toItems) |
| 40 | File Upload Security | done: photos resized to 768 px JPEG on the phone (strips EXIF location), data-URL type/size checked on the server, never stored |
| 41 | Webhooks | done (n8n, inactive): WhatsApp webhook verifies Meta's token; replies only inside the 24 h window → go needed |
| 42 | Background Jobs | not relevant: static PWA, no server, database or accounts |
| 43 | Cron Jobs | not relevant: static PWA, no server, database or accounts |
| 44 | Cache Invalidation | done: versioned cache name in sw.js, old caches deleted on activate |
| 45 | Read Replicas | not relevant: static PWA, no server, database or accounts |
| 46 | Horizontal vs Vertical Scaling | not relevant: static PWA, no server, database or accounts (CDN serves static files) |
| 47 | Stateless Services | done: the function keeps no state except a best-effort rate-limit map |
| 48 | Health Checks | done: health-check workflow calls /api/parse with '2 idli' (inactive until live, A334) |
| 49 | Graceful Shutdown | not relevant: static PWA, no server, database or accounts |
| 50 | Alerting | missing until live: Telegram alert in n8n/thali-health-check.json → A334 |
| 51 | Distributed Tracing | not relevant: static PWA, no server, database or accounts |
| 52 | Structured Logging | not relevant: static PWA, no server, database or accounts |
| 53 | Error Tracking | missing: no error reporting service (privacy first); A334 decides after go |
| 54 | Uptime Monitoring | missing until live → A334 |
| 55 | Feature Flags | done: Pro features gated by planStatus(); prices in one table (src/pricing.js) |
| 56 | Staging Environments | done: Netlify deploy previews when deployed; local http.server today |
| 57 | Infrastructure as Code | done: netlify.toml holds headers and publish settings |
| 58 | Code Review | done: ponytail-review / eng_check before ticks |
| 59 | Branching Strategies | done: main + lane claims (00-hq/TEAM.md) |
| 60 | Semantic Versioning | done: package.json version |
| 61 | API Versioning | done: single endpoint /api/parse, body shape documented in README |
| 62 | API Documentation | done: README 'AI helper' section |
| 63 | Unit vs Integration vs End-to-End Tests | done: unit tests (node --test) + 390 px tap sweep in a real browser |
| 64 | Load Testing | missing: load test of /api/parse before launch → A334 (free model limits matter more: 50 req/day without credits) |
| 65 | Debugging | done: pure logic in testable modules |
| 66 | Profiling | done: page + JS under the 250 KB budget (eng_check) |
| 67 | Time Zones | done: diary dates use the phone's local date (localDate), not UTC; tested across month/year ends |
| 68 | Character Encoding | done: UTF-8 meta; Telugu/Hindi text with bundled OFL fonts |
| 69 | Concurrency | done: one user per device; no shared state |
| 70 | Async / Await | done: every await wrapped (askAi, photo shrink, import) |
| 71 | Memory Leaks | done: object URLs revoked after photo/backup; debounce timers cleared |
| 72 | Cost Monitoring | done: free tiers; AI cost cap = OpenRouter free tier (20/min, 50/day; 1,000/day after a one-time $10 top-up, Akhil's call) → A700 |
| 73 | Disaster Recovery | done: redeploy from git; no server state |
| 74 | Data Privacy (GDPR) | done: diary only on the phone; meal text/photo sent only on an AI tap and not stored; privacy note in Settings; 'Delete all my data' (DPDP) |
| 75 | Accessibility | missing: axe pass before go → A334 (tap sweep and labels done) |
| 76 | Mobile Responsiveness | done: tap sweep PASS at 390 px light + dark on 9 screens + 404 (8 Dec) |
| 77 | Performance Budgets | auto: PASS |
| 78 | Technical Debt | done: open work tracked in ROADMAP.md (A334) and each app README |
| 79 | Reading Documentation | done: browser API docs followed (MDN) |
| 80 | Reading Error Messages | done: errors shown in plain words |
| 81 | Content Security Policy | auto: PASS |
| 82 | Security Headers | auto: PASS |
| 83 | Clickjacking | auto: PASS |
| 84 | SSRF | done: the function only calls one fixed URL (openrouter.ai); user input never becomes a URL |
| 85 | Open Redirects | done: #say= deep link only fills the text box (decoded, capped, sanitized) |
| 86 | Path Traversal | not relevant: static PWA, no server, database or accounts |
| 87 | Command Injection | not relevant: static PWA, no server, database or accounts |
| 88 | Mass Assignment | not relevant: static PWA, no server, database or accounts |
| 89 | IDOR | not relevant: no accounts or logins |
| 90 | Brute Force Protection | not relevant: no accounts or logins |
| 91 | Account Lockout | not relevant: no accounts or logins |
| 92 | Password Reset Flows | not relevant: no accounts or logins |
| 93 | Magic Links | not relevant: no accounts or logins |
| 94 | Passkeys | not relevant: no accounts or logins |
| 95 | Single Sign-On (SSO) | not relevant: no accounts or logins |
| 96 | Role-Based Access Control | not relevant: no accounts or logins |
| 97 | Row-Level Security | not relevant: static PWA, no server, database or accounts |
| 98 | API Keys | done: OpenRouter key only on the server (Netlify env), never in browser code (eng_check secrets PASS) |
| 99 | Token Expiration and Refresh | not relevant: no accounts or logins |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | not relevant: no cookies |
| 101 | Secret Rotation | done: key rotation = change OPENROUTER_API_KEY in Netlify; nothing else holds it |
| 102 | Audit Logs | not relevant: no accounts or logins |
| 103 | Encryption at Rest | not relevant: nothing stored by us; device storage is the phone's |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | not relevant: no accounts or logins |
| 106 | Salting | not relevant: no accounts or logins |
| 107 | Penetration Testing | missing until live: A205 scan on the live URL → A334 |
| 108 | Multiple Servers / Redundancy | done when deployed: Netlify CDN edge copies |
| 109 | Auto Scaling | not relevant: static PWA, no server, database or accounts (CDN) |
| 110 | Sharding | not relevant: static PWA, no server, database or accounts |
| 111 | Pagination + Limits | auto: PASS |
| 112 | Failover | auto: PASS |
| 113 | Graceful Degradation | auto: PASS |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | manual |
| 118 | Delete Account and Data | manual |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | manual |
| 123 | Private Storage Buckets | manual |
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
