# Engineering checks: hq-site

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (147) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py hq-site --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Security Headers: Strict-Transport-Security | PASS | in 00-hq/site/netlify.toml |
| Security Headers: X-Content-Type-Options | PASS | in 00-hq/site/netlify.toml |
| Security Headers: Referrer-Policy | PASS | in 00-hq/site/netlify.toml |
| Security Headers: Permissions-Policy | PASS | in 00-hq/site/netlify.toml |
| Content Security Policy | PASS | default-src 'self'; script-src 'self'; style-src 'self' 'uns |
| Clickjacking | PASS | frame-ancestors / X-Frame-Options |
| Inline JS vs CSP | PASS | none |
| Inline on*= handlers | PASS |  |
| Custom 404 page | PASS |  |
| target=_blank has rel=noopener | PASS |  |
| Encryption in Transit (no http:// links) | PASS |  |
| Secrets Management (no keys in browser code) | PASS |  |
| XSS sinks (innerHTML/eval with variables) | WARN | review: pay-core.mjs, site.js |
| Rate Limiting: 00-hq/site/netlify/functions/app-order.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-order.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tl-stats.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/tl-stats.mjs | WARN | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-file.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-file.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/chat.mjs | PASS | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/chat.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-stand-verify.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-stand-verify.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/pv-relay.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/pv-relay.mjs | WARN | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/reviews.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/reviews.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-restore.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-restore.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-stand-order.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-stand-order.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/kit-verify.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/kit-verify.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-stand.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-stand.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-pay.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-pay.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-paypal-webhook.mjs | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/app-paypal-webhook.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-paypal-order.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-paypal-order.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tlb-refresh.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/tlb-refresh.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/review.mjs | PASS | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/review.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-link.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-link.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-dodo-webhook.mjs | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/app-dodo-webhook.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tlb-buy.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/tlb-buy.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tlb-ref.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/tlb-ref.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-claim.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-claim.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-verify.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-verify.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/region.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/region.mjs | WARN | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-video.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-video.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tlb-key.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/tlb-key.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-status.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-status.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/submission-created.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/submission-created.mjs | WARN | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tlb-webhook.mjs | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/tlb-webhook.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/kit-order.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/kit-order.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/pv-api.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/pv-api.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-paypal-capture.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-paypal-capture.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/tl-hit.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/tl-hit.mjs | WARN | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-revise.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-revise.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-dodo-checkout.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-dodo-checkout.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/kit-pay.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/kit-pay.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/kit-webhook.mjs | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/kit-webhook.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-unlock.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-unlock.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-dodo-confirm.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/app-dodo-confirm.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/ms-brief.mjs | PASS | no limit |
| Input caps: 00-hq/site/netlify/functions/ms-brief.mjs | PASS | no input length cap |
| Rate Limiting: 00-hq/site/netlify/functions/app-webhook.mjs | WARN | webhook: platform-signed, rate set by sender |
| Input caps: 00-hq/site/netlify/functions/app-webhook.mjs | PASS | no input length cap |
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | 1 file(s) call AI, all with fallback |
| Graceful Degradation (browser fetch failures are caught) | PASS | 13 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 200 KB |
| Timeouts (every server fetch() call has signal: AbortSignal.timeout) | PASS | 66 server file(s) checked per call |
| Email Normalisation (trim + lowercase before storing or looking up) | PASS | no hit |
| Real Names (apostrophes, accents, Indian scripts pass) | PASS | no hit |
| Relay and Alias Emails (Hide My Email, plus-addresses, long domains pass) | PASS | no hit |
| CORS Lockdown (no wildcard origin on routes that read a login) | PASS | no hit |
| Debug Mode Off in Production | PASS | no hit |
| Phone Photo Uploads (iPhone HEIC accepted: accept="image/*" or lists heic) | PASS | no photo input that shuts out HEIC |
| Authentication: login safety (tokens, JWT, roles, OTP, default passwords, account-exists replies) | WARN | dash.mjs:154 USER-ENUM |
| Cookies, logs, redirects (COOKIE-FLAGS, LOG-SECRET, OPEN-REDIRECT) | PASS | no cookie missing HttpOnly/Secure/SameSite, no secret logged, no request-built redirect |
| Injection (PATH-TRAVERSAL, TLS-OFF, SQL-STRING, CMD-INJECTION) | PASS | no request-built file path, TLS check left on, no string-built SQL or shell command |
| Pen-test attacks (rows 124-143: IP spoof, cache poisoning, weak random, ReDoS input, SSTI, bcrypt 72-byte, CBC, XXE, JWT alg, WebSocket origin, GraphQL aliases, prototype pollution, timing) | PASS | no spoofable IP header, no Math.random secret, no input-built regex, no template eval, no CBC, no XXE, WebSockets check Origin, JWT algorithms pinned |
| CI safety (workflow permissions, job timeouts, SHA-pinned actions, no script injection or echoed secrets, cron runs locked) | PASS | 127 workflow(s) checked |

## All 147 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | manual |
| 2 | Rate Limiting | auto: WARN |
| 3 | Environment Variables | manual |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | auto: WARN |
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
| 53 | Error Tracking | done (live after next deploy, C91): window.onerror + unhandledrejection → /api/chat `client_error` log line; emails, numbers, query strings scrubbed; 3 per page (`tests/test_error_beacon.py`, `chat.test.mjs`) |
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
| 64 | Load Testing | missing: A303: `tests/load_chat.mjs`: local 50 users p95 1.4 s PASS; live 20 Nov p95 8.1 s, 4/70 = 503, limiter gave 0 429s. 27 Nov fix built (shared count in Netlify Blobs, hashed day keys; 4.5 s model deadline → polite busy 429): `limiter.test.mjs` + `limiter_blobs.test.mjs` PASS; live re-run after the HQ deploy go |
| 65 | Debugging | manual |
| 66 | Profiling | missing: A302: Lighthouse budget `00-hq/site/lighthouserc.json` (job hq-site in lighthouse.yml): LCP 1.9 s, 275 KB, 0 third-party PASS; CLS 0.116 + TBT 1.1 s warn |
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
| 107 | Penetration Testing | fix built, live after C91: `tests/pentest_live.py` (passive, ~25 requests): 21 pass, 3 fail (test + function source served) → 404 redirects in netlify.toml |
| 108 | Multiple Servers / Redundancy | done: static pages on Netlify's CDN (many locations); chat is a serverless function; it calls Groq/OpenRouter directly, so the single free Render router is not needed |
| 109 | Auto Scaling | platform: Netlify functions scale per request |
| 110 | Sharding | not relevant: no database |
| 111 | Pagination + Limits | done: no list reads (eng_check 111 PASS) |
| 112 | Failover | done: chat tries 3 free models in turn (Groq gpt-oss-20b → Groq Qwen → OpenRouter), then a polite 503 |
| 113 | Graceful Degradation | done: if chat fails, the page shows an offline message pointing to the contact form; the form still works (site.js/app.js) |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | done: kit and app checkouts keep the payment ID and offer Check again; Razorpay holds the order and email (17 Dec 2026) |
| 118 | Delete Account and Data | done: delete by one email or WhatsApp DELETE (privacy.html) |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | done: contact form honeypot + Netlify Forms; chat per-visitor limit |
| 123 | Private Storage Buckets | not relevant: no storage buckets; Netlify Blobs holds only rate counts |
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
| 146 | Owner Admin Page | not relevant: the site keeps no buyer accounts (payment company keeps buyer data); sales ledger lists sales (A541) |
| 147 | Feature Off Switch Without a Deploy | missing: A542 (KIT_SALES / APP_DODO_ON need a deploy) |

## A242 engine flow: HQ morning brief (`00-hq/agent-engine/flows/hq-morning-brief.json`, 20 Nov 2026)
| Check | Status |
|---|---|
| Input validation | done: roadmap lines parsed only inside "Agent queue" / "CEO queue", task files must be JSON lists, statuses whitelisted, K ids pattern-checked, 900 KB per file and 5000 task rows max (`test_hq_morning_brief.js`) |
| Prompt injection | done: no model call; instruction-like roadmap text is not shown, only its id |
| Output escaping | done: HTML-escaped, control/bidi chars stripped, titles cut at 90/110 whole characters (emoji + Telugu tests), message capped at 4000 chars |
| Edge cases | done: empty queue, 300+300 open items (3 shown each), 8 blocked (6 shown), duplicate ids, two lanes claiming one item, CEO items waiting 7+ days (age kept in static data, closed ones forgotten) |
| Timeouts / retries | done: 10 s timeout, 3 tries, 5 s apart, per file; one bad file is named and the rest still briefed |
| Outage | done: ROADMAP.md unreadable → one warning a day, then silence |
| Secrets / privacy | done: GET of public repo files only, no keys in the file, private Telegram chat only, no public URL, ships `active: false` |
| Spam control | done: one message a day at 07:00 IST |
