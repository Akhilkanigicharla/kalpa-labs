# Engineering checks: kits

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (145) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py kits --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| Secrets Management (no keys in code) | PASS | keys only from environment / GitHub secrets |
| Timeouts (every HTTP call has timeout=) | PASS |  |
| Pagination + Limits (every list read has limit=) | PASS | no unbounded list reads |
| Email Normalisation (trim + lowercase before storing or looking up) | PASS | no hit |
| Real Names (apostrophes, accents, Indian scripts pass) | PASS | no hit |
| Relay and Alias Emails (Hide My Email, plus-addresses, long domains pass) | PASS | no hit |
| CORS Lockdown (no wildcard origin on routes that read a login) | PASS | no hit |
| Debug Mode Off in Production | PASS | no hit |
| Authentication: login safety (tokens, JWT, roles, OTP, default passwords, account-exists replies) | PASS | no token in localStorage, JWTs verified, no default passwords |
| Injection (PATH-TRAVERSAL, TLS-OFF, SQL-STRING, CMD-INJECTION) | PASS | no request-built file path, TLS check left on, no string-built SQL or shell command |
| Pen-test attacks (rows 124-143: IP spoof, cache poisoning, weak random, ReDoS input, SSTI, bcrypt 72-byte, CBC, XXE, JWT alg, WebSocket origin, GraphQL aliases, prototype pollution, timing) | PASS | no spoofable IP header, no Math.random secret, no input-built regex, no template eval, no CBC, no XXE, WebSockets check Origin, JWT algorithms pinned |
| Python safety (UNSAFE-LOAD, TEXT-ENCODING, NAIVE-DATETIME) | PASS | no pickle/yaml/torch load of outside data, text files opened with encoding=, time zones on every now() |

## All 145 items (fill: done / not relevant + why / missing + roadmap id)

| # | Item | Status |
|---|---|---|
| 1 | Load Balancing | manual |
| 2 | Rate Limiting | manual |
| 3 | Environment Variables | manual |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | Not relevant: no accounts anywhere in the kits by design (students complain about login locks); progress stays on the phone. |
| 6 | Authorization | Not relevant: no accounts, no server data to authorise. |
| 7 | Input Validation | Tracker v2 (A368): done: every backup file, stored state and mock form value goes through `core.js` checks (size cap 2 MB, schema, enum, ISO dates, number ranges, unknown topics dropped, `__proto__` ignored); tests with hostile input. |
| 8 | HTTP Status Codes | manual |
| 9 | Error Handling | Tracker v2 (A368): done: load failure shows 'Your progress is safe' + Try again; storage errors show a banner; all storage in try/catch (tests). |
| 10 | Automated Testing | Done: tracker `node --test 03-kits/tracker-app/tests/core.test.js` (18) + `pytest 03-kits/tracker-app/tests` (16); engine `pytest 03-kits/engine/tests`. |
| 11 | Database Indexing | manual |
| 12 | Database Migrations | manual |
| 13 | Backups | Tracker v2 (A368): done: 'Save a backup file' / 'Load a backup file' (JSON) in More; `navigator.storage.persist()` asks the phone not to clear data. |
| 14 | Caching | Tracker v2 (A368): done: service worker caches the app (cache first), version = content hash written by build.py, old caches deleted on activate. |
| 15 | CDNs | manual |
| 16 | Logging | Not relevant: no tracking or analytics by design (brief: no accounts, no tracking). |
| 17 | Monitoring | Not relevant for the tracker: static files, nothing to monitor beyond the host; smoke after a deploy (A227). |
| 18 | Timeouts | auto: PASS |
| 19 | Exponential Backoff | manual |
| 20 | Idempotency | Tracker v2 (A368): done: ticks are idempotent per day (tick, untick, undo); import replaces state as a whole. |
| 21 | Circuit Breakers | manual |
| 22 | Reverse Proxies | manual |
| 23 | API Gateways | manual |
| 24 | Docker | manual |
| 25 | CI/CD | manual |
| 26 | Message Queues | manual |
| 27 | HTTPS / TLS | Tracker: HSTS + upgrade-insecure-requests in `web/_headers`; service workers only run on https. |
| 28 | Session Management | Not relevant: no sessions. |
| 29 | Two-Factor Authentication | Not relevant: no accounts. |
| 30 | SQL Injection | Not relevant: no database. |
| 31 | XSS (Cross-Site Scripting) | Tracker v2 (A368): done: DOM built with textContent/createElement only (no innerHTML); strict CSP script-src 'self'; hostile mock name '<img onerror>' shown as text (test). |
| 32 | CSRF | Not relevant: no server, no forms posting anywhere (form-action 'none'). |
| 33 | Dependency Vulnerabilities | manual |
| 34 | Principle of Least Privilege | Tracker v2 (A368): done: Permissions-Policy turns off camera, mic, location, payment, USB; connect-src 'self' only. |
| 35 | Race Conditions | Tracker v2 (A368): done: one tab writes one localStorage key; timer stores its start time, so a second open tab shows the same countdown. |
| 36 | Connection Pooling | manual |
| 37 | Database Normalization | manual |
| 38 | Soft Deletes | Tracker v2 (A368): done: deleting a mock test has Undo for 10 s; Clear all asks with the exam named. |
| 39 | Data Validation on the Server | manual |
| 40 | File Upload Security | Tracker v2 (A368): done: backup import checks size before reading, parses JSON only, never runs or shows file content as HTML (tests: 2 MB+ file, broken JSON, other exam). |
| 41 | Webhooks | manual |
| 42 | Background Jobs | manual |
| 43 | Cron Jobs | manual |
| 44 | Cache Invalidation | Tracker v2 (A368): done: cache name carries a content hash; sw.js served no-cache (`_headers`). |
| 45 | Read Replicas | manual |
| 46 | Horizontal vs Vertical Scaling | manual |
| 47 | Stateless Services | Tracker: stateless static files; all state on the student's phone. |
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
| 63 | Unit vs Integration vs End-to-End Tests | Tracker: unit (core.test.js), end-to-end in Chromium (test_app.py: welcome, tick/undo, revision next day, timer, mocks, backup, reset, offline, 404). |
| 64 | Load Testing | manual |
| 65 | Debugging | manual |
| 66 | Profiling | manual |
| 67 | Time Zones | Tracker v2 (A368): done: study days are the phone's local calendar day (YYYY-MM-DD strings), tested across month and year ends. |
| 68 | Character Encoding | Tracker v2 (A368): done: UTF-8 everywhere; Telugu and Hindi labels, emoji in names (tests); fonts self-hosted with Telugu + Devanagari. |
| 69 | Concurrency | manual |
| 70 | Async / Await | manual |
| 71 | Memory Leaks | manual |
| 72 | Cost Monitoring | manual |
| 73 | Disaster Recovery | manual |
| 74 | Data Privacy (GDPR) | Tracker v2 (A368): done: no personal data collected; progress never leaves the phone (DPDP: nothing to process). No outside requests (test). |
| 75 | Accessibility | Tracker v2 (A368): done: real buttons, labels on every field, aria-live toast, role=timer, chart has a text label, focus ring, reduced motion respected. |
| 76 | Mobile Responsiveness | Tracker v2 (A368): done: 390 px tap sweep light + dark on every screen and dialog (test_app.py). |
| 77 | Performance Budgets | Tracker: page + JS ≈ 40 KB (auto row in eng-check-site.md); fonts 360 KB cached once. |
| 78 | Technical Debt | manual |
| 79 | Reading Documentation | manual |
| 80 | Reading Error Messages | manual |
| 81 | Content Security Policy | Tracker: strict CSP (meta + `_headers`), script-src 'self', no inline script (auto rows in eng-check-site.md). |
| 82 | Security Headers | Tracker: `web/_headers` (HSTS, nosniff, Referrer-Policy, X-Frame-Options, Permissions-Policy, CSP). |
| 83 | Clickjacking | Tracker: frame-ancestors 'none' + X-Frame-Options DENY in `_headers`. |
| 84 | SSRF | manual |
| 85 | Open Redirects | Not relevant: no redirects; the only outside link is the exam's official site from the data file (https checked in build). |
| 86 | Path Traversal | Not relevant: static host, no file paths from users. |
| 87 | Command Injection | manual |
| 88 | Mass Assignment | Tracker v2 (A368): done: import copies only known fields into a fresh state (unknown keys dropped). |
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
| 103 | Encryption at Rest | Not relevant: data is on the student's own phone; the phone's own encryption applies. |
| 104 | Encryption in Transit | Tracker: https only (HSTS); no network after first open. |
| 105 | Hashing vs Encryption | manual |
| 106 | Salting | manual |
| 107 | Penetration Testing | manual |
| 108 | Multiple Servers / Redundancy | not relevant: kit files + scheduled scripts, no live server |
| 109 | Auto Scaling | not relevant: no live traffic |
| 110 | Sharding | not relevant: no database |
| 111 | Pagination + Limits | done: no unbounded list reads (eng_check 111 PASS) |
| 112 | Failover | not relevant: no live AI calls (kit content is made in batch and reviewed) |
| 113 | Graceful Degradation | not relevant: no live server calls |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | manual |
| 117 | Payment After Lost Signal | done: see the HQ site row (kit checkout, 17 Dec 2026) |
| 118 | Delete Account and Data | done: privacy.html kit section; delete by one message |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | not relevant: no public form in the kit builders |
| 123 | Private Storage Buckets | not relevant: no storage buckets |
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

## A242 engine flow: exam-date alert drafts (`00-hq/agent-engine/flows/b3-exam-alerts.json`, 20 Nov 2026)
| Check | Status |
|---|---|
| Input validation | done: safe exam ids, real ISO dates only (2026-02-30 rejected), event text 1–300 chars, junk rows skipped, 300 rows max (`test_b3_exam_alerts.js`) |
| Source trust | done: only CONFIRMED dates with an https link on .gov.in / .nic.in / .ac.in / .edu.in become drafts; blogs, missing links, `javascript:` and look-alike hosts flagged, TO_VERIFY listed but never drafted |
| Prompt injection | done: no model call; instruction-like rows skipped and their text not shown |
| Output escaping | done: HTML-escaped, control/bidi chars stripped, long names cut on whole characters (Telugu/Hindi safe) |
| Edge cases | done: date change (shows old date), new date in the past flagged, two exams same day flagged once, 7-day and 1-day reminders once each, first run only seeds |
| Personal data (DPDP) | done: feed holds exam dates only; no student data; drafts go only to Akhil's private chat |
| Timeouts / retries | done: 10 s timeout, 3 tries, 5 s apart |
| Outage / bad file | done: missing, non-JSON, non-list or >600 KB → one warning a day |
| Spam control | done: one message a day max, 10 drafts shown, sent list capped at 3000 |
| Messages to students | not relevant here: the flow never messages students; sending needs opt-in WhatsApp templates + Akhil's "go" |
| Public surface | done: schedule trigger only, `active: false`, one GET of a public repo file |
| Go gate | waits A241 / C79 (engine up) and Akhil's "go" |

## A242 engine flow: 5-language doubt bot (`00-hq/agent-engine/flows/b3-doubt-bot.json`, 20 Nov 2026)
| Check | Status |
|---|---|
| Auth | done: webhook needs a header key (credential "b3 doubt bot key", Akhil sets); ships `active: false` |
| Input validation | done: text must be a string, 3–1000 chars after cleaning; user id `[\w.:@+-]{1,64}` or 400 (`test_b3_doubt_bot.js`) |
| Rate limits | done: 20 doubts per user per IST day, 300 per day overall, 429 after that; free-model quota protected |
| Prompt injection | done: instruction-like doubts never reach the model (fixed reply); doubt sent as quoted data; answers mentioning prompts/instructions replaced |
| Cheating / leaks | done: leaked-paper, proxy, hacking, bribe requests answered with a fixed refusal in the student's language; answers offering papers/groups replaced |
| Output checks | done: no links, emails, phone numbers; ≤1500 chars; Telugu/Hindi script must match, Tenglish/Hinglish must stay in English letters; `<think>` stripped |
| 5 languages | done: English, Telugu script, Hindi script, Tenglish, Hinglish detected (15 sample doubts); every fixed reply exists in all 5 |
| Personal data (DPDP) | done: doubt text never stored; emails/numbers masked before the model; user id kept only as a hash for the daily count; n8n execution saving off |
| Timeouts / retries | done: 25 s model timeout, 2 tries; model error → polite retry message, never a crash |
| Response headers | done: JSON only, `Cache-Control: no-store`, `nosniff`; internal reason never sent to the student |
| Exam facts | done: prompt sends dates, fees and rules to the official notification; model never invents them |
| Go gate | waits A241 / C79 (engine up), the OpenRouter key and Akhil's "go" before any student uses it |

## Study app (`03-kits/study-app`, 23 Dec 2026, draft PR, not live)

Static PWA, no server, no account; the rows below are the ones that apply. Tests: `node --test 03-kits/study-app/tests/*.test.js` (54), `python3 -m pytest -q 03-kits/study-app/tests` (CI).

| Area | Status |
|---|---|
| Security headers / CSP | done: `web/_headers` (HSTS, nosniff, no-referrer, DENY framing, COOP, Permissions-Policy, CSP `default-src 'self'`, no inline script or style) + the same CSP in a meta tag; no outside requests (test) |
| Input validation | done: exam date, hours (0.5-10), goal (3-7), retention (0.75-0.97) clamped in the pure modules (tests) |
| Prototype pollution / hostile files | done: backup import has a 5 MB cap, app tag, known exam ids, topic-id shape, every card and review checked, `__proto__` keys dropped (tests) |
| XSS | done: all text goes in with `textContent` (`ui/dom.js h()`), never `innerHTML` |
| Secrets | done: none in the code; sync ships OFF with an empty URL and key (test) |
| Timeouts / backoff | done: fetch aborts after 15 s; IndexedDB open gives up after 4 s and falls back to memory; sync backoff 1 s to 60 s (test) |
| Pagination / limits | done: sync reads 500 rows a page and pushes at most 500; review log read capped at 200,000 rows |
| Offline / failover | done: service worker caches the shell; exam files cached and kept in IndexedDB (test: works offline) |
| Delete my data | done: Settings > Delete everything (typed confirm) clears plan, progress and review log on the phone |
| Backups | done: backup file out and in, with Undo; older tracker backups convert |
| Data minimisation (DPDP) | done: no name, email or phone is asked; nothing leaves the phone |
| Dependencies | done: one, ts-fsrs 5.4.2 (MIT), vendored unmodified, sha256 pinned in a test, licence beside it |
| Logging | done: every review is logged on the phone (FSRS fields); no analytics |
| Rate limiting, auth, CORS, webhooks | not relevant until sync or payments are on (both off; see README) |
| File size rule | done: every new code file is under 300 lines |
