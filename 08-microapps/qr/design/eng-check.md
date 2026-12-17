# Engineering checks: qr

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (123) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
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
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | no AI calls |
| Graceful Degradation (browser fetch failures are caught) | PASS | no server calls |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 16 KB |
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

## All 123 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | not relevant: static page, no server, database or accounts |
| 2 | Rate Limiting | not relevant: static page, no server, database or accounts (nothing to rate-limit) |
| 3 | Environment Variables | not relevant: no secrets or server config |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | auto: PASS |
| 6 | Authorization | not relevant: no accounts or logins |
| 7 | Input Validation | done: payload.js validates every field (http(s)-only links, UPI ID pattern, amount range, Wi-Fi length, phone); unit-tested with hostile input |
| 8 | HTTP Status Codes | done: static host returns 200/404; custom 404.html |
| 9 | Error Handling | done: try/catch around storage and QR overflow; errors shown in place in the user's language |
| 10 | Automated Testing | done: `npm test` (node --test) in quality.yml (A448); `npm run test:browser` = 390 px Chromium decode test, run before ticks |
| 11 | Database Indexing | not relevant: static page, no server, database or accounts |
| 12 | Database Migrations | not relevant: static page, no server, database or accounts |
| 13 | Backups | done: code in git; nothing typed is stored by us |
| 14 | Caching | done: browser HTTP cache of our own static files; no service worker in v1 |
| 15 | CDNs | done: Netlify's CDN when deployed (netlify.toml); not live yet |
| 16 | Logging | not relevant: static page, no server, database or accounts (no server logs) |
| 17 | Monitoring | missing until live: uptime check after go (A448 follow-up) |
| 18 | Timeouts | auto: PASS |
| 19 | Exponential Backoff | not relevant: static page, no server, database or accounts (no outside fetch) |
| 20 | Idempotency | not relevant: static page, no server, database or accounts |
| 21 | Circuit Breakers | not relevant: static page, no server, database or accounts |
| 22 | Reverse Proxies | not relevant: static page, no server, database or accounts |
| 23 | API Gateways | not relevant: static page, no server, database or accounts |
| 24 | Docker | not relevant: static files |
| 25 | CI/CD | done: quality.yml runs `npm test` + eng_check on every push (A448) |
| 26 | Message Queues | not relevant: static page, no server, database or accounts |
| 27 | HTTPS / TLS | done: HSTS + upgrade-insecure-requests in netlify.toml |
| 28 | Session Management | not relevant: no accounts or logins |
| 29 | Two-Factor Authentication | not relevant: no accounts or logins |
| 30 | SQL Injection | not relevant: static page, no server, database or accounts |
| 31 | XSS (Cross-Site Scripting) | done: strict CSP (no inline script); result shown as <img> data URL + textContent, never innerHTML; SVG title escaped (tested) |
| 32 | CSRF | not relevant: static page, no server, database or accounts (no state-changing requests) |
| 33 | Dependency Vulnerabilities | done: one vendored MIT runtime file (qrcode-generator 2.0.4); jsqr is test-only |
| 34 | Principle of Least Privilege | done: Permissions-Policy turns off unused device APIs; CSP blocks outside requests |
| 35 | Race Conditions | done: single-user, single-tab; object URLs revoked before each new code |
| 36 | Connection Pooling | not relevant: static page, no server, database or accounts |
| 37 | Database Normalization | not relevant: static page, no server, database or accounts |
| 38 | Soft Deletes | not relevant: static page, no server, database or accounts |
| 39 | Data Validation on the Server | not relevant: static page, no server, database or accounts |
| 40 | File Upload Security | not relevant: no uploads to any server |
| 41 | Webhooks | not relevant: static page, no server, database or accounts |
| 42 | Background Jobs | not relevant: static page, no server, database or accounts |
| 43 | Cron Jobs | not relevant: static page, no server, database or accounts |
| 44 | Cache Invalidation | not relevant: no service worker; static files only |
| 45 | Read Replicas | not relevant: static page, no server, database or accounts |
| 46 | Horizontal vs Vertical Scaling | not relevant: static page, no server, database or accounts (CDN serves static files) |
| 47 | Stateless Services | not relevant: static page, no server, database or accounts |
| 48 | Health Checks | not relevant: static page, no server, database or accounts |
| 49 | Graceful Shutdown | not relevant: static page, no server, database or accounts |
| 50 | Alerting | missing until live (A448 follow-up) |
| 51 | Distributed Tracing | not relevant: static page, no server, database or accounts |
| 52 | Structured Logging | not relevant: static page, no server, database or accounts |
| 53 | Error Tracking | missing: no error reporting by design (privacy first; would need a server) |
| 54 | Uptime Monitoring | missing until live (A448 follow-up) |
| 55 | Feature Flags | not relevant: prototype, one version |
| 56 | Staging Environments | done: local http.server + tests today; Netlify deploy previews when deployed |
| 57 | Infrastructure as Code | done: netlify.toml holds headers and publish settings |
| 58 | Code Review | done: ponytail-review / eng_check before ticks |
| 59 | Branching Strategies | done: main + lane claims (00-hq/TEAM.md) |
| 60 | Semantic Versioning | done: package.json version |
| 61 | API Versioning | not relevant: static page, no server, database or accounts |
| 62 | API Documentation | not relevant: static page, no server, database or accounts |
| 63 | Unit vs Integration vs End-to-End Tests | done: unit + round-trip decode (jsQR) + 390 px end-to-end decode of screen image and downloaded PNG |
| 64 | Load Testing | not relevant: static page, no server, database or accounts (static files on a CDN) |
| 65 | Debugging | done: pure logic in testable modules |
| 66 | Profiling | done: no build; page + vendored encoder are small static files (eng_check budget PASS) |
| 67 | Time Zones | not relevant: no dates or times |
| 68 | Character Encoding | done: UTF-8 meta and UTF-8 QR byte mode; Telugu/Hindi/emoji round-trip tested |
| 69 | Concurrency | done: one user per device; no shared state |
| 70 | Async / Await | done: canvas.toBlob callback + img.decode wrapped; no network calls |
| 71 | Memory Leaks | done: every object URL revoked before the next code is made |
| 72 | Cost Monitoring | done: static hosting on free tier; Netlify credit budget tool (A222) |
| 73 | Disaster Recovery | done: redeploy from git; no server state |
| 74 | Data Privacy (GDPR) | done: nothing typed leaves the phone (CSP connect-src 'none'); privacy.html (DPDP 2023); Wi-Fi password masked on screen |
| 75 | Accessibility | done 8 Dec: test_axe.py (axe-core 4.10.3) at 390 px light + dark on app (UPI, Wi-Fi, error states), privacy, 404 → 0 serious/critical |
| 76 | Mobile Responsiveness | done: tap sweep PASS at 390 px light + dark (8 Dec) + browser test |
| 77 | Performance Budgets | auto: PASS |
| 78 | Technical Debt | done: open work in ROADMAP.md (A448) and qr/README.md (dynamic codes v1.1, bulk CSV) |
| 79 | Reading Documentation | done: NPCI UPI link format and ZXing Wi-Fi format; MDN for canvas/Blob |
| 80 | Reading Error Messages | done: errors shown in plain words |
| 81 | Content Security Policy | auto: PASS |
| 82 | Security Headers | auto: PASS |
| 83 | Clickjacking | auto: PASS |
| 84 | SSRF | not relevant: static page, no server, database or accounts |
| 85 | Open Redirects | not relevant: no redirects in v1 (dynamic short links in v1.1 must allow http(s) only, same as payload.url) |
| 86 | Path Traversal | not relevant: static page, no server, database or accounts |
| 87 | Command Injection | not relevant: static page, no server, database or accounts |
| 88 | Mass Assignment | not relevant: static page, no server, database or accounts |
| 89 | IDOR | not relevant: no accounts or logins |
| 90 | Brute Force Protection | not relevant: no accounts or logins |
| 91 | Account Lockout | not relevant: no accounts or logins |
| 92 | Password Reset Flows | not relevant: no accounts or logins |
| 93 | Magic Links | not relevant: no accounts or logins |
| 94 | Passkeys | not relevant: no accounts or logins |
| 95 | Single Sign-On (SSO) | not relevant: no accounts or logins |
| 96 | Role-Based Access Control | not relevant: no accounts or logins |
| 97 | Row-Level Security | not relevant: static page, no server, database or accounts |
| 98 | API Keys | not relevant: no API keys used |
| 99 | Token Expiration and Refresh | not relevant: no accounts or logins |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | not relevant: no cookies |
| 101 | Secret Rotation | not relevant: no secrets |
| 102 | Audit Logs | not relevant: no accounts or logins |
| 103 | Encryption at Rest | not relevant: nothing stored by us; device storage is the phone's |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | not relevant: no accounts or logins |
| 106 | Salting | not relevant: no accounts or logins |
| 107 | Penetration Testing | missing until live: A205 scan on the live URL after go |
| 108 | Multiple Servers / Redundancy | done when deployed: Netlify CDN edge copies |
| 109 | Auto Scaling | not relevant: static page, no server, database or accounts (CDN) |
| 110 | Sharding | not relevant: static page, no server, database or accounts |
| 111 | Pagination + Limits | auto: PASS |
| 112 | Failover | auto: PASS |
| 113 | Graceful Degradation | auto: PASS |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | not relevant: no payment in the app |
| 118 | Delete Account and Data | done: keeps only language and theme on the device |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | not relevant: no form sends anything |
| 123 | Private Storage Buckets | not relevant: no server |
