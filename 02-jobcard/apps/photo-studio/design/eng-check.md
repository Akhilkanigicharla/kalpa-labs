# Engineering checks: photo-studio

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (147) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py photo-studio --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Security Headers: Strict-Transport-Security | PASS | in 02-jobcard/apps/photo-studio/netlify.toml |
| Security Headers: X-Content-Type-Options | PASS | in 02-jobcard/apps/photo-studio/netlify.toml |
| Security Headers: Referrer-Policy | PASS | in 02-jobcard/apps/photo-studio/netlify.toml |
| Security Headers: Permissions-Policy | PASS | in 02-jobcard/apps/photo-studio/netlify.toml |
| Content Security Policy | PASS | default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; st |
| Clickjacking | PASS | frame-ancestors / X-Frame-Options |
| Inline JS vs CSP | PASS | none |
| Inline on*= handlers | PASS |  |
| Custom 404 page | PASS |  |
| target=_blank has rel=noopener | PASS |  |
| Encryption in Transit (no http:// links) | PASS |  |
| Secrets Management (no keys in browser code) | PASS |  |
| XSS sinks (innerHTML/eval with variables) | WARN | review: ui-util.mjs |
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | no AI calls |
| Graceful Degradation (browser fetch failures are caught) | PASS | 3 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 87 KB |
| Timeouts (every server fetch() call has signal: AbortSignal.timeout) | PASS | 0 server file(s) checked per call |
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
| 1 | Load Balancing | not relevant: static PWA, no server, database or accounts |
| 2 | Rate Limiting | done: the app is static; its checkout functions limit per IP (order/verify 20/min, unlock check 60/min, restore 10/min, `00-hq/site/netlify/functions/_apps/pay-core.mjs`). In-memory per function copy (reset on cold start). |
| 3 | Environment Variables | not relevant: no secrets or server config |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | not relevant: no accounts or logins |
| 6 | Authorization | done (17 Dec 2026): clean photos only when the Kalpa server confirms the stored unlock (HMAC with APP_UNLOCK_SECRET, `POST /apps/api/unlock`); a hand-typed unlock is refused (`test/unlock.test.mjs`). |
| 7 | Input Validation | done (22 Dec 2026): `fileProblem` / `imageProblem` in core.mjs give a plain message for no file, a non-photo, an empty file, over 40 MB or over 100 megapixels (`test/core.test.mjs`, wiring in `test/ui.test.mjs`); nothing reaches a server |
| 8 | HTTP Status Codes | done: static host returns 200/404; custom 404.html (A328) |
| 9 | Error Handling | done: try/catch around storage, parsing, photo decoding and device APIs; a failed save shows a plain line under the buttons instead of an uncaught error (22 Dec 2026, `test/ui.test.mjs`). The app uses no camera API (file picker only; "Take a photo" is a file input with `capture`). 23 Dec 2026: the face finder is optional: any load or run failure (no WebAssembly SIMD, no WebGL, low memory) returns null and the box is fitted by hand; a newer photo cancels an older search (`test/ui.test.mjs`). |
| 10 | Automated Testing | done: `npm test` (node --test), in CI quality.yml since A328 |
| 11 | Database Indexing | not relevant: static PWA, no server, database or accounts |
| 12 | Database Migrations | not relevant: static PWA, no server, database or accounts |
| 13 | Backups | done: code in git; user data never leaves the device (nothing of ours to back up) |
| 14 | Caching | done: service worker / browser cache of our own files; the 15 MB face finder is cached on first use in its own cache, not at install (23 Dec 2026) |
| 15 | CDNs | done: Netlify's CDN when deployed (netlify.toml); not live yet |
| 16 | Logging | done (17 Dec 2026): one JSON line per order / verify / unlock / restore in the Netlify function log (`log()` in pay-core.mjs: event, item, payment ID, status). Test since 22 Dec 2026: even when Razorpay returns an email and phone, the log lines hold only those four fields (`test/unlock.test.mjs`). |
| 17 | Monitoring | missing: no uptime check covers /apps/photo/ yet (worlds-health.yml does not list it) → A331 |
| 18 | Timeouts | not relevant: static PWA, no server, database or accounts (no outside fetch) |
| 19 | Exponential Backoff | not relevant: static PWA, no server, database or accounts (no outside fetch) |
| 20 | Idempotency | done: pay button locks while busy; verify and restore give the same unlock for the same payment; Save buttons run one save at a time (`once()` in app.js). |
| 21 | Circuit Breakers | not relevant: static PWA, no server, database or accounts |
| 22 | Reverse Proxies | not relevant: static PWA, no server, database or accounts |
| 23 | API Gateways | not relevant: static PWA, no server, database or accounts |
| 24 | Docker | not relevant: static files |
| 25 | CI/CD | done: quality.yml runs tests + eng_check on every push (A328) |
| 26 | Message Queues | not relevant: static PWA, no server, database or accounts |
| 27 | HTTPS / TLS | done: HSTS + upgrade-insecure-requests in netlify.toml |
| 28 | Session Management | not relevant: no accounts or logins |
| 29 | Two-Factor Authentication | not relevant: no accounts or logins |
| 30 | SQL Injection | not relevant: static PWA, no server, database or accounts |
| 31 | XSS (Cross-Site Scripting) | done: strict CSP (no inline script) + eng_check XSS-sink scan PASS |
| 32 | CSRF | not relevant: static PWA, no server, database or accounts (no state-changing requests) |
| 33 | Dependency Vulnerabilities | done: no npm dependencies. 23 Dec 2026: MediaPipe Tasks Vision 0.10.35 (Apache-2.0) is vendored unmodified in `vendor/mediapipe/` with SHA-256 per file in NOTICE.md, checked by `test/ui.test.mjs`; upgrade by replacing the whole set |
| 34 | Principle of Least Privilege | done: Permissions-Policy turns off unused device APIs; CSP blocks outside requests |
| 35 | Race Conditions | done: single-user, single-tab, synchronous state |
| 36 | Connection Pooling | not relevant: static PWA, no server, database or accounts |
| 37 | Database Normalization | not relevant: static PWA, no server, database or accounts |
| 38 | Soft Deletes | not relevant: static PWA, no server, database or accounts |
| 39 | Data Validation on the Server | done: amount, currency and item come from catalog.json; verify and restore re-fetch the payment and order from Razorpay (captured, amount, currency, item). |
| 40 | File Upload Security | done: photo stays on the phone; only image/* accepted, decode errors caught, never uploaded |
| 41 | Webhooks | missing: no Razorpay `payment.captured` webhook yet (needs Akhil to create it and its secret); "Restore with payment ID" covers a closed page meanwhile. |
| 42 | Background Jobs | not relevant: static PWA, no server, database or accounts |
| 43 | Cron Jobs | not relevant: static PWA, no server, database or accounts |
| 44 | Cache Invalidation | done: versioned cache name in sw.js, old caches deleted on activate |
| 45 | Read Replicas | not relevant: static PWA, no server, database or accounts |
| 46 | Horizontal vs Vertical Scaling | not relevant: static PWA, no server, database or accounts (CDN serves static files) |
| 47 | Stateless Services | not relevant: static PWA, no server, database or accounts |
| 48 | Health Checks | not relevant: static PWA, no server, database or accounts |
| 49 | Graceful Shutdown | not relevant: static PWA, no server, database or accounts |
| 50 | Alerting | missing until live → A331 |
| 51 | Distributed Tracing | not relevant: static PWA, no server, database or accounts |
| 52 | Structured Logging | not relevant: static PWA, no server, database or accounts |
| 53 | Error Tracking | missing: no error reporting (would need a server; privacy first) → A331 |
| 54 | Uptime Monitoring | missing until live → A331 |
| 55 | Feature Flags | not relevant: prototype, one version |
| 56 | Staging Environments | done: Netlify deploy previews when deployed; local http.server today |
| 57 | Infrastructure as Code | done: netlify.toml holds headers and publish settings |
| 58 | Code Review | done: ponytail-review / eng_check before ticks |
| 59 | Branching Strategies | done: main + lane claims (00-hq/TEAM.md) |
| 60 | Semantic Versioning | done: package.json version |
| 61 | API Versioning | not relevant: static PWA, no server, database or accounts |
| 62 | API Documentation | not relevant: static PWA, no server, database or accounts |
| 63 | Unit vs Integration vs End-to-End Tests | done: unit tests (node --test) + 390 px tap sweep in a real browser |
| 64 | Load Testing | not relevant: static PWA, no server, database or accounts (static files on a CDN) |
| 65 | Debugging | done: pure logic in testable modules |
| 66 | Profiling | done: page + JS under the 250 KB budget (eng_check) |
| 67 | Time Zones | not relevant: no times shown |
| 68 | Character Encoding | done: UTF-8 meta; Telugu/Hindi text with bundled OFL fonts |
| 69 | Concurrency | done: one user per device; no shared state |
| 70 | Async / Await | done: async calls wrapped in try/catch |
| 71 | Memory Leaks | done: object URLs revoked after save |
| 72 | Cost Monitoring | done: static hosting on free tier; Netlify credit budget tool (A222) |
| 73 | Disaster Recovery | done: redeploy from git; no server state |
| 74 | Data Privacy (GDPR) | done: photos never leave the phone (no upload code; CSP connect-src 'self'). The face finder runs on the phone from files served by this site; it sends nothing (23 Dec 2026) |
| 75 | Accessibility | done 21 Nov (A331): `00-hq/site/tests/test_axe.py` (axe-core 4.10.3) at 390 px light + dark on the app, its main screens and 404 → 0 serious/critical |
| 76 | Mobile Responsiveness | done: tap sweep PASS at 390 px light + dark (21 Nov) |
| 77 | Performance Budgets | auto: PASS for the page. Honest note (23 Dec 2026): the face finder adds 15.2 MB (wasm 11.2 MB, face model 3.8 MB, mask model 0.25 MB) on the first photo only, loaded after the photo shows and cached; CI Chromium (23 Dec): ready in 277 ms from a local server, first analysis 112 ms face + 53 ms mask, then about 13 + 18 ms; phone timings still to measure (README) |
| 78 | Technical Debt | done: open work tracked in ROADMAP.md (A331) and each app README |
| 79 | Reading Documentation | done: browser API docs followed (MDN) |
| 80 | Reading Error Messages | done: errors shown in plain words |
| 81 | Content Security Policy | auto: PASS |
| 82 | Security Headers | auto: PASS |
| 83 | Clickjacking | auto: PASS |
| 84 | SSRF | not relevant: static PWA, no server, database or accounts |
| 85 | Open Redirects | not relevant: no redirect parameters |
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
| 98 | API Keys | not relevant: no API keys used |
| 99 | Token Expiration and Refresh | done (17 Dec 2026): the unlock end date is inside the signature; "no end" is refused for the 30-day offer; restore never stretches it (days count from Razorpay's payment time). |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | not relevant: no cookies |
| 101 | Secret Rotation | done (17 Dec 2026): unlocks are signed with their own APP_UNLOCK_SECRET, not the Razorpay secret, so Razorpay keys can rotate without breaking unlocks. Rotating APP_UNLOCK_SECRET itself would end every unlock (buyers restore with their payment ID). |
| 102 | Audit Logs | not relevant: no accounts or logins |
| 103 | Encryption at Rest | not relevant: nothing stored by us; device storage is the phone's |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | not relevant: no accounts or logins |
| 106 | Salting | not relevant: no accounts or logins |
| 107 | Penetration Testing | missing until live: A205 scan on the live URL after go → A331 |
| 108 | Multiple Servers / Redundancy | done when deployed: Netlify CDN edge copies |
| 109 | Auto Scaling | not relevant: static PWA, no server, database or accounts (CDN) |
| 110 | Sharding | not relevant: static PWA, no server, database or accounts |
| 111 | Pagination + Limits | auto: PASS |
| 112 | Failover | auto: PASS |
| 113 | Graceful Degradation | auto: PASS |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | done (17 Dec 2026): "Paid already? Restore with your payment ID" in the app and on the pay page asks Razorpay again and gives the same unlock. |
| 118 | Delete Account and Data | done: photos are never stored or sent |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | not relevant: no form sends anything |
| 123 | Private Storage Buckets | not relevant: no server |
| 124 | HTTP/2 Rapid Reset (CVE-2023-44487) | not relevant: Netlify runs the HTTP layer |
| 125 | Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") | not relevant: no passwords or usernames |
| 126 | SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) | not relevant: no SAML |
| 127 | nOAuth email spoof (Descope, Jun 2023) | not relevant: no sign-in |
| 128 | GraphQL aliases and batching | not relevant: no GraphQL |
| 129 | 2FA / one-time code replay (RFC 6238 §5.2) | not relevant: no one-time codes |
| 130 | ReDoS (catastrophic backtracking) | done: no regex built from input; the payment-ID check is anchored and bounded (`PID` in unlock.mjs) |
| 131 | JWT algorithm confusion (alg none, RS256→HS256) | not relevant: no JWT; the unlock is an HMAC checked by the server with a constant-time compare |
| 132 | HTTP request smuggling | not relevant: Netlify runs the HTTP layer |
| 133 | Web cache poisoning | done: static files and Netlify headers; the unlock check is a POST and is not cached |
| 134 | Spoofed IP header | done: rate limits use the client IP Netlify gives the function, not a request header (pay-core.mjs) |
| 135 | Views bypass RLS (Supabase linter 0010) | not relevant: no database |
| 136 | Math.random tokens | done: no Math.random secret; the server signs unlocks with node:crypto HMAC |
| 137 | Timing attack on secret comparison | done: the server compares unlock signatures with timingSafeEqual (`same()` in pay-core.mjs) |
| 138 | Padding oracle | not relevant: no CBC encryption |
| 139 | Prototype pollution | done: JSON from storage is read field by field into a new object (`readStored`), never merged |
| 140 | Server-side template injection | not relevant: no server templates |
| 141 | XXE file read | not relevant: no XML |
| 142 | WebSocket hijacking (CWE-1385) | not relevant: no WebSockets |
| 143 | Unicode username takeover (Spotify, 2013) | not relevant: no usernames |
| 144 | Nothing Internal in a Deploy | done: the page shows only customer text; no build notes, keys or internal names (eng_check secrets scan PASS) |
| 145 | Clone Test | manual: copy the folder to a clean machine and run `npm test` (no installs needed) |
| 146 | Owner Admin Page | manual |
| 147 | Feature Off Switch Without a Deploy | manual |
