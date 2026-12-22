# Engineering checks: pinveil

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (145) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py pinveil --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Security Headers: Strict-Transport-Security | PASS | in 08-microapps/pinveil/netlify.toml |
| Security Headers: X-Content-Type-Options | PASS | in 08-microapps/pinveil/netlify.toml |
| Security Headers: Referrer-Policy | PASS | in 08-microapps/pinveil/netlify.toml |
| Security Headers: Permissions-Policy | PASS | in 08-microapps/pinveil/netlify.toml |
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
| Graceful Degradation (browser fetch failures are caught) | PASS | 4 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 20 KB |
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

## All 145 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | manual |
| 2 | Rate Limiting | manual |
| 3 | Environment Variables | manual |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | auto: PASS |
| 6 | Authorization | manual |
| 7 | Input Validation | manual |
| 8 | HTTP Status Codes | manual |
| 9 | Error Handling | manual |
| 10 | Automated Testing | manual |
| 11 | Database Indexing | manual |
| 12 | Database Migrations | manual |
| 13 | Backups | manual |
| 14 | Caching | manual |
| 15 | CDNs | manual |
| 16 | Logging | manual |
| 17 | Monitoring | manual |
| 18 | Timeouts | auto: PASS |
| 19 | Exponential Backoff | manual |
| 20 | Idempotency | manual |
| 21 | Circuit Breakers | manual |
| 22 | Reverse Proxies | manual |
| 23 | API Gateways | manual |
| 24 | Docker | manual |
| 25 | CI/CD | manual |
| 26 | Message Queues | manual |
| 27 | HTTPS / TLS | manual |
| 28 | Session Management | manual |
| 29 | Two-Factor Authentication | manual |
| 30 | SQL Injection | manual |
| 31 | XSS (Cross-Site Scripting) | manual |
| 32 | CSRF | manual |
| 33 | Dependency Vulnerabilities | manual |
| 34 | Principle of Least Privilege | manual |
| 35 | Race Conditions | manual |
| 36 | Connection Pooling | manual |
| 37 | Database Normalization | manual |
| 38 | Soft Deletes | manual |
| 39 | Data Validation on the Server | manual |
| 40 | File Upload Security | manual |
| 41 | Webhooks | manual |
| 42 | Background Jobs | manual |
| 43 | Cron Jobs | manual |
| 44 | Cache Invalidation | manual |
| 45 | Read Replicas | manual |
| 46 | Horizontal vs Vertical Scaling | manual |
| 47 | Stateless Services | manual |
| 48 | Health Checks | manual |
| 49 | Graceful Shutdown | manual |
| 50 | Alerting | manual |
| 51 | Distributed Tracing | manual |
| 52 | Structured Logging | manual |
| 53 | Error Tracking | manual |
| 54 | Uptime Monitoring | manual |
| 55 | Feature Flags | manual |
| 56 | Staging Environments | manual |
| 57 | Infrastructure as Code | manual |
| 58 | Code Review | manual |
| 59 | Branching Strategies | manual |
| 60 | Semantic Versioning | manual |
| 61 | API Versioning | manual |
| 62 | API Documentation | manual |
| 63 | Unit vs Integration vs End-to-End Tests | manual |
| 64 | Load Testing | manual |
| 65 | Debugging | manual |
| 66 | Profiling | manual |
| 67 | Time Zones | manual |
| 68 | Character Encoding | manual |
| 69 | Concurrency | manual |
| 70 | Async / Await | manual |
| 71 | Memory Leaks | manual |
| 72 | Cost Monitoring | manual |
| 73 | Disaster Recovery | manual |
| 74 | Data Privacy (GDPR) | manual |
| 75 | Accessibility | manual |
| 76 | Mobile Responsiveness | manual |
| 77 | Performance Budgets | auto: PASS |
| 78 | Technical Debt | manual |
| 79 | Reading Documentation | manual |
| 80 | Reading Error Messages | manual |
| 81 | Content Security Policy | auto: PASS |
| 82 | Security Headers | auto: PASS |
| 83 | Clickjacking | auto: PASS |
| 84 | SSRF | manual |
| 85 | Open Redirects | manual |
| 86 | Path Traversal | manual |
| 87 | Command Injection | manual |
| 88 | Mass Assignment | manual |
| 89 | IDOR | manual |
| 90 | Brute Force Protection | manual |
| 91 | Account Lockout | manual |
| 92 | Password Reset Flows | manual |
| 93 | Magic Links | manual |
| 94 | Passkeys | manual |
| 95 | Single Sign-On (SSO) | manual |
| 96 | Role-Based Access Control | manual |
| 97 | Row-Level Security | manual |
| 98 | API Keys | manual |
| 99 | Token Expiration and Refresh | manual |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | manual |
| 101 | Secret Rotation | manual |
| 102 | Audit Logs | manual |
| 103 | Encryption at Rest | manual |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | manual |
| 106 | Salting | manual |
| 107 | Penetration Testing | manual |
| 108 | Multiple Servers / Redundancy | manual |
| 109 | Auto Scaling | manual |
| 110 | Sharding | manual |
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

## Manual rows that matter for a PIN pad

| Check | Status | Proof |
|---|---|---|
| Random numbers from a secure source (pen-test 136, "Math.random tokens") | ✅ | `core.js` uses `crypto.getRandomValues` with rejection sampling; test fails if `Math.random` appears in `src/`; chi-square test over 20,000 layouts |
| Constant-time compare (pen-test 137, timing) | ✅ | `constEq` + PBKDF2 hash compare; tested |
| Stored secret hashing | ✅ | PBKDF2-SHA256, 600,000 rounds (OWASP 2023), 16-byte random salt |
| Rate limits / brute force | ✅ | 5 free tries, then 30 s doubling to 1 h (`lockoutMs`), tested |
| Input validation / Unicode digits (pen-test 143) | ✅ | only ASCII `0-9`, length 4-8; full-width digits rejected (test) |
| Secrets in code | ✅ | none; no keys, no server |
| Network / data leaving the page | ✅ | CSP `connect-src 'none'` in page meta and `netlify.toml`; test fails on fetch/XHR/beacon/WebSocket |
| Clickjacking | ✅ | `X-Frame-Options: DENY` + `frame-ancestors 'none'` |
| Phone Veil channel input | ✅ | phone view accepts only a 16-hex id and only 10-digit layouts; labels stripped to digits |
| Wipe on leave | ✅ | `visibilitychange` resets the pad (test) |
| Logging of PINs | ✅ | nothing logged; the demo PIN lives only as a hash in tab memory |
| Phone Veil relay (22 Dec) | ✅ | `00-hq/site/netlify/functions/_pinveil/relay.mjs`: strict room (32 hex) / seq / base64url checks, 1,200-byte body cap, 414 on long URLs, JSON content-type only, 300/min per visitor, 10-minute expiry, sequence only goes up (replay refused), no-store + nosniff, no IP stored; 5 tests in `00-hq/site/tests/pinveil-relay.test.mjs` |
| End-to-end encryption | ✅ | AES-256-GCM in the browser, key only in the QR #fragment (never sent), AAD binds room + seq, key wiped from the phone's address bar; tamper / wrong room / wrong seq / wrong key all fail (`test/relay.test.mjs`) |
| Server-side rows (auth, DB, CORS, RLS, SAML, JWT, GraphQL, smuggling, cache poisoning…) | ➖ | The relay has no accounts, no database and no cross-site use (same-origin only); a server check of the PIN (Pro) is not built |
ails (Hide My Email, plus-addresses, long domains pass) | PASS | no hit |
| CORS Lockdown (no wildcard origin on routes that read a login) | PASS | no hit |
| Debug Mode Off in Production | PASS | no hit |
| Phone Photo Uploads (iPhone HEIC accepted: accept="image/*" or lists heic) | PASS | no photo input that shuts out HEIC |
| Authentication: login safety (tokens, JWT, roles, OTP, default passwords, account-exists replies) | PASS | no token in localStorage, JWTs verified, no default passwords |
| Cookies, logs, redirects (COOKIE-FLAGS, LOG-SECRET, OPEN-REDIRECT) | PASS | no cookie missing HttpOnly/Secure/SameSite, no secret logged, no request-built redirect |
| Injection (PATH-TRAVERSAL, TLS-OFF, SQL-STRING, CMD-INJECTION) | PASS | no request-built file path, TLS check left on, no string-built SQL or shell command |
| Pen-test attacks (rows 124-143: IP spoof, cache poisoning, weak random, ReDoS input, SSTI, bcrypt 72-byte, CBC, XXE, JWT alg, WebSocket origin, GraphQL aliases, prototype pollution, timing) | PASS | no spoofable IP header, no Math.random secret, no input-built regex, no template eval, no CBC, no XXE, WebSockets check Origin, JWT algorithms pinned |
