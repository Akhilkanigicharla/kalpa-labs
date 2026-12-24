# Engineering checks (from Akhil's reel, 12 Nov 2026)

107 items from the "Who's gonna tell vibe coders about..." reel, plus 6 scale items (108–113, 20 Nov 2026), 10 normal-user and SaaS-security items (114–123, 17 Dec 2026) 20 pen-test attacks (124–143, 18 Dec 2026), 2 anti-clone items (144–145, 22 Dec 2026) and 2 owner-admin items (146–147, 23 Dec 2026) (screenshots in `checklists/engineering-reel-*.png`).
Every Kalpa page and service is checked against this list, plus `UX-PATTERNS.md` (20) and `SEO-CHECKS.md` (20).
Status is for the public site (`00-hq/site`). Items that only matter where there are logins or a database name the world they apply to.

| # | Item | What we do on the site | Status |
|---|---|---|---|
| 1 | Load Balancing | Netlify/Render do it for us | platform |
| 2 | Rate Limiting | chat: 12 msgs/min per visitor (429) | done |
| 3 | Environment Variables | keys only in Netlify env | done |
| 4 | Secrets Management | GitHub/Netlify secrets set by Akhil | done |
| 5 | Authentication | no logins on the public site | n/a site; BotBhai owner app |
| 6 | Authorization | - | n/a site; BotBhai owner app |
| 7 | Input Validation | form + chat check length, phone, name | done |
| 8 | HTTP Status Codes | chat returns 400/405/413/429/503 | done |
| 9 | Error Handling | form "details are safe" + Try again | done |
| 10 | Automated Testing | tap sweep, SEO, form, chat tests | done |
| 11 | Database Indexing | - | BotBhai / JobCard |
| 12 | Database Migrations | - | BotBhai / JobCard |
| 13 | Backups | - | BotBhai / JobCard |
| 14 | Caching | fonts cached 1 year | done |
| 15 | CDNs | Netlify edge | platform |
| 16 | Logging | - | chat fn logs to Netlify |
| 17 | Monitoring | - | daily scheduled check |
| 18 | Timeouts | model calls stop after 20 s | done |
| 19 | Exponential Backoff | chat retries 1 s, 2 s + jitter; 429 not retried | done |
| 20 | Idempotency | form double-tap guard | check |
| 21 | Circuit Breakers | falls to next free model | done |
| 22 | Reverse Proxies | platform | platform |
| 23 | API Gateways | platform | platform |
| 24 | Docker | n8n on Render | n8n |
| 25 | CI/CD | GitHub Actions | done |
| 26 | Message Queues | KL Tasks table | n8n |
| 27 | HTTPS / TLS | HSTS header | done |
| 28 | Session Management | - | BotBhai owner app |
| 29 | Two-Factor Authentication | - | Akhil's accounts |
| 30 | SQL Injection | no SQL on site | BotBhai |
| 31 | XSS (Cross-Site Scripting) | textContent only; 404 hostile-address test | done |
| 32 | CSRF | - | n/a no cookies on site |
| 33 | Dependency Vulnerabilities | HQ site: 1 pinned dependency (`@netlify/blobs`); `00-hq/tools/dep_audit.py` audits every package-lock.json in CI, high/critical fails; `00-hq/tools/py_dep_audit.py` (A504, 19 Dec 2026) audits every requirements*.txt tree and every pinned `pip install` in workflows with pip-audit, any known hole fails unless `py_dep_allow.json` lists it with a reason and an end date | done |
| 34 | Principle of Least Privilege | - | all worlds |
| 35 | Race Conditions | - | BotBhai bookings |
| 36 | Connection Pooling | - | BotBhai |
| 37 | Database Normalization | - | BotBhai |
| 38 | Soft Deletes | - | BotBhai |
| 39 | Data Validation on the Server | chat fn re-checks lead fields, caps text at 1,000 | done |
| 40 | File Upload Security | no uploads on site | JobCard |
| 41 | Webhooks | - | BotBhai WhatsApp |
| 42 | Background Jobs | - | n8n |
| 43 | Cron Jobs | - | GitHub Actions |
| 44 | Cache Invalidation | app.js?v=<hash>, checked by test_assets.py | done |
| 45 | Read Replicas | - | later |
| 46 | Horizontal vs Vertical Scaling | - | later |
| 47 | Stateless Services | chat fn keeps no state | done |
| 48 | Health Checks | - | daily scheduled check |
| 49 | Graceful Shutdown | - | n8n |
| 50 | Alerting | - | Telegram 9 PM |
| 51 | Distributed Tracing | - | later |
| 52 | Structured Logging | chat fn: one JSON line per request, no text or IP | done |
| 53 | Error Tracking | window.onerror + unhandledrejection → /api/chat `client_error` log line; emails, numbers, query strings scrubbed; 3 per page (`tests/test_error_beacon.py`, `chat.test.mjs`) | done (live after next deploy, C91) |
| 54 | Uptime Monitoring | - | scheduled check |
| 55 | Feature Flags | - | later |
| 56 | Staging Environments | Netlify deploy preview | check |
| 57 | Infrastructure as Code | netlify.toml, workflows | done |
| 58 | Code Review | ponytail-review | done |
| 59 | Branching Strategies | main + lanes | done |
| 60 | Semantic Versioning | extension 0.1.0 | done |
| 61 | API Versioning | - | later |
| 62 | API Documentation | - | later |
| 63 | Unit vs Integration vs End-to-End Tests | unit + browser tests | done |
| 64 | Load Testing | `tests/load_chat.mjs`: local 50 users p95 1.4 s PASS; live 20 Nov p95 8.1 s, 4/70 = 503, limiter gave 0 429s | missing: A303 |
| 65 | Debugging | systematic-debugging skill | done |
| 66 | Profiling | Lighthouse budget `00-hq/site/lighthouserc.json` (job hq-site in lighthouse.yml): LCP 1.9 s, 275 KB, 0 third-party PASS; CLS 0.116 + TBT 1.1 s warn | missing: A302 |
| 67 | Time Zones | IST shown | check |
| 68 | Character Encoding | UTF-8, Telugu text | done |
| 69 | Concurrency | - | BotBhai |
| 70 | Async / Await | - | done |
| 71 | Memory Leaks | one animation loop, pauses off-screen | done |
| 72 | Cost Monitoring | free tiers, tokens.csv | done |
| 73 | Disaster Recovery | code in GitHub | check |
| 74 | Data Privacy (GDPR) | DPDP privacy notice | done |
| 75 | Accessibility | keyboard, labels, 44 px taps | done |
| 76 | Mobile Responsiveness | 390 px tests | done |
| 77 | Performance Budgets | index + app.js under 160 KB (test) | done |
| 78 | Technical Debt | - | ongoing |
| 79 | Reading Documentation | - | habit |
| 80 | Reading Error Messages | - | habit |
| 81 | Content Security Policy | script-src 'self', tested with the header on | done |
| 82 | Security Headers | + X-Frame-Options, Permissions-Policy, COOP | done |
| 83 | Clickjacking | frame-ancestors 'none' + DENY | done |
| 84 | SSRF | chat fn calls fixed hosts only | done |
| 85 | Open Redirects | no redirect params; the one off-site rule `/go/*` reaches only `https://clnk.in/` (`test_headers.py`) and is `Disallow`ed in robots.txt | done |
| 86 | Path Traversal | no file paths from users | done |
| 87 | Command Injection | no shell from users | done |
| 88 | Mass Assignment | lead fields whitelisted | done |
| 89 | IDOR | - | BotBhai owner app |
| 90 | Brute Force Protection | - | BotBhai owner app |
| 91 | Account Lockout | - | BotBhai owner app |
| 92 | Password Reset Flows | - | BotBhai owner app |
| 93 | Magic Links | - | BotBhai owner app |
| 94 | Passkeys | - | later |
| 95 | Single Sign-On (SSO) | - | later |
| 96 | Role-Based Access Control | - | BotBhai owner app |
| 97 | Row-Level Security | - | Supabase tables |
| 98 | API Keys | server only | done |
| 99 | Token Expiration and Refresh | - | BotBhai owner app |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | site sets no cookies | done |
| 101 | Secret Rotation | - | Akhil, every 90 days |
| 102 | Audit Logs | - | BotBhai owner app |
| 103 | Encryption at Rest | - | Supabase default |
| 104 | Encryption in Transit | HTTPS | done |
| 105 | Hashing vs Encryption | - | BotBhai owner app |
| 106 | Salting | - | BotBhai owner app |
| 107 | Penetration Testing | `tests/pentest_live.py` (passive, ~25 requests): 21 pass, 3 fail (test + function source served) → 404 redirects in netlify.toml | fix built, live after C91 |

### Added 20 Nov 2026: scale reel ("Vibe coded app production pe daali…", design_with_vinod)
Its 20 items were compared with the list above. 14 were already covered. These 6 were missing:

| # | Item | What we do on the site | Status |
|---|---|---|---|
| 108 | Multiple Servers / Redundancy | Netlify CDN edges; chat calls models directly, so the single free Render router isn't on the path | done (per-world rows in each eng-check.md) |
| 109 | Auto Scaling | Netlify functions scale by platform | platform |
| 110 | Sharding | one small Supabase DB per world; not needed below ~10 lakh rows | not relevant (scale) |
| 111 | Pagination + Limits | every list read pages (dbAll/restAll) or has limit=; machine-checked | done (eng_check 111) |
| 112 | Failover | AI calls fall back model → model → fixed reply; DB calls time out; machine-checked | done (eng_check 112) |
| 113 | Graceful Degradation | every browser call catches failure and the page keeps working; machine-checked | done (eng_check 113) |

### Added 17 Dec 2026: two of Akhil's reels ("10 Ways a NORMAL User Breaks Your Vibe Coded App" and "19 security holes to close on your vibe-coded SaaS app")
Akhil, 17 Dec 2026: "enhance the whole kalpalabs with all the features and add this a standard for going forward". Each reel item was matched to the list above first; only the 10 that were missing became new rows. (Row numbers are this file's; `00-hq/quality/ENGINEERING-CHECKLIST.md` numbers its own 114 practices separately.) Audit of every world: `00-hq/audit/reel-checklists-2026-12-17.md`.

**Already covered (reel item → row):**
Normal user: double-tapped pay → 20 Idempotency (pay buttons lock on the first tap, the server checks the order) · password reset email → 92 · another time zone → 67 (store UTC, show the user's zone, "today" is the user's today) · 10,000 at once → 36 Connection Pooling + 14 Caching + 64 Load Testing (load test before a launch, not after).
Security holes: row level security → 97 · auth on every API route → 5, 6 (+ eng_check login row) · never trust the frontend → 39 · rate limiting → 2 · sanitize user input → 7, 31 · parameterized queries → 30 (eng_check SQL-STRING) · HTTPS everywhere → 27, 104 · stop IDOR bugs → 89 · log admin actions → 102 · hide admin pages properly → 96 + hacker test 1 (a hidden link is not a lock; the server checks the role) · update vulnerable packages → 33 · check file upload types → 40 · Claude security review → 107 + 58 (run the `security-review` skill on any change to login, payments or uploads) · security headers → 82 · verify webhook signatures → 41.

| # | Item | Kalpa rule | Status |
|---|---|---|---|
| 114 | Email Normalisation | trim + lowercase an email before storing, comparing or looking it up (`Ravi@Gmail.com ` and `ravi@gmail.com` are one person); show it back as typed | eng_check WARN rule; per world in eng-check.md |
| 115 | Real Names | names with apostrophes, hyphens, dots, accents, Telugu/Hindi script and emoji are accepted (O'Brien, D'Souza, Sai-Kiran, రవి); escape on output and use parameterised writes instead of rejecting characters | eng_check WARN rule (letters-only name regex) |
| 116 | Phone Photo Uploads | photo inputs use `accept="image/*"` (an iPhone then hands over a JPG copy of its HEIC photo); a HEIC that arrives anyway gets a clear "save it as JPG" message; huge photos get a size message; EXIF rotation respected | eng_check WARN rule (photo input that shuts out HEIC) |
| 117 | Payment After Lost Signal | if the phone loses signal after paying: the payment is checked on the server (verify retry or a signed webhook), the page offers "Check again" with the payment ID, delivery never depends on the browser staying open, and nobody is charged twice | manual, per payment flow |
| 118 | Delete Account and Data | every product that keeps a person's data has an in-product delete (local apps: one "clear everything" button) or a one-message delete request that really deletes (DPDP right to erasure; app stores require in-app account deletion when an app creates accounts) | manual, per product |
| 119 | Relay and Alias Emails | Apple "Hide My Email" (`@privaterelay.appleid.com`), `+tags` and long domains (`.photography`) pass every email check; never demand a "real" address | eng_check WARN rule (relay block or 2-4 letter domain cap) |
| 120 | CORS Lockdown | `Access-Control-Allow-Origin: *` only on public, login-free endpoints (website chat); routes that read a login send no CORS header (same-site only); never echo `Origin` with credentials | eng_check WARN rule |
| 121 | Debug Mode Off in Production | no `debug=True`, `DEBUG = True`, `"debug": true` or public source maps in anything deployed; errors reach users as plain words, stack traces stay in logs | eng_check FAIL rule |
| 122 | Bot Check on Public Forms | every public form that sends a message, books or creates something has a free bot check: Cloudflare Turnstile (BotBhai bookings), or a honeypot field + rate limit for simple contact forms | manual, per form |
| 123 | Private Storage Buckets | Supabase/R2 buckets are private; files go out by short signed links; no bucket is created `public` | eng_check FAIL rule (STORAGE-PUBLIC in the database row) |

### Added 18 Dec 2026: Akhil's reels "20 (pen-test level) ways a stranger hacks your vibecoded app" and "10 Ways a NORMAL User Breaks Your Vibe Coded App"
Akhil, 18 Dec 2026: "Check all to whole kalpalabs and enhance to that leval". The 10 normal-user breaks were already
rows on 17 Dec (20, 114-119, 92, 67, 36/14/64; see the section above) and were checked again. The 20 attacks became
rows 124-143. Each row was checked against two or three real sources (OWASP, NVD, vendor advisories, PortSwigger, the
original write-ups); sources and the per-world results are in `00-hq/audit/reel-checklists-2026-12-18.md`.
Machine rules run in `eng_check.py` (row "Pen-test attacks", every world, every push) and `00-hq/tools/redos/` (CI).

| # | Item | Kalpa rule | Status |
|---|---|---|---|
| 124 | HTTP/2 Rapid Reset (CVE-2023-44487) | no server of ours faces the internet without a patched front: Netlify (mitigated Oct 2023), Cloudflare (Deals site, webhook door); the Oracle servers open only SSH (n8n and the coder on 127.0.0.1). A new public server goes behind Cloudflare or a patched nginx/Caddy (Caddy ≥ 2.7.5) | platform + manual |
| 125 | Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") | never bcrypt joined values (id + name + password); bcrypt only a password, or use PBKDF2/Argon2 | eng_check BCRYPT-CONCAT (FAIL) |
| 126 | SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) | no SAML in Kalpa; if a client ever needs SSO, use the provider's maintained library at the patched version and test a forged response | not relevant (no SAML) |
| 127 | nOAuth email spoof (Descope, Jun 2023) | a login is tied to the provider's user id (`sub`, or Supabase's user id), never to the email claim; accounts are not merged by email | manual (BotBhai admin: Supabase user id) |
| 128 | GraphQL aliases and batching | no GraphQL in Kalpa; a GraphQL server must cap aliases, depth and batch size and rate-limit per operation | eng_check GRAPHQL-ALIASES (WARN) |
| 129 | 2FA / one-time code replay (RFC 6238 §5.2) | a code works once: a used code is refused for any other session or chat; tries are capped | done: BotBhai `/owner` code (telegram.test.js) |
| 130 | ReDoS (catastrophic backtracking) | no exponential regex anywhere; cut the input to its cap before any regex runs; never build a regex from outside text | `redos_check.mjs` (exponential FAIL, quadratic WARN) + eng_check REGEX-FROM-INPUT |
| 131 | JWT algorithm confusion (alg none, RS256→HS256) | `jwt.verify` / `jwt.decode` always get a pinned `algorithms` list, or the token goes to Supabase Auth to check | eng_check JWT-ALG + JWT-NO-VERIFY (FAIL) |
| 132 | HTTP request smuggling | one front (Netlify/Cloudflare) speaks to our code; we run no proxy chain of our own; a new self-hosted proxy rejects requests with both Content-Length and Transfer-Encoding | platform + manual |
| 133 | Web cache poisoning | function responses are not cached publicly; no link or page is built from `X-Forwarded-Host` or other unkeyed headers | eng_check CACHE-POISON (FAIL) |
| 134 | Spoofed IP header | limits key on `context.ip` / `x-nf-client-connection-ip` (Netlify) or `cf-connecting-ip` (Cloudflare), never on `X-Forwarded-For` | eng_check IP-SPOOF (FAIL) |
| 135 | Views bypass RLS (Supabase linter 0010) | every view is `with (security_invoker = on)` (Postgres 15+) | eng_check VIEW-DEFINER (FAIL) |
| 136 | Math.random tokens | ids and codes a server trusts come from `crypto.randomUUID()` / `getRandomValues()` / `randomBytes()` / Python `secrets` | eng_check WEAK-RANDOM-JS + WEAK-RANDOM (FAIL) |
| 137 | Timing attack on secret comparison | signatures, keys and codes are compared with `timingSafeEqual` / `hmac.compare_digest` (or a hash of both) | eng_check SECRET-EQ (WARN) |
| 138 | Padding oracle | AES-GCM only (authenticated); no AES-CBC | eng_check CBC-MODE (FAIL) |
| 139 | Prototype pollution | outside JSON is read into known fields only; hand-written deep merges skip `__proto__`, `constructor`, `prototype` | eng_check PROTO-POLLUTION (WARN) |
| 140 | Server-side template injection | templates are fixed files; outside text is only ever a value; no `new Function`, `vm`, `render_template_string` on outside text | eng_check TEMPLATE-INJECTION (FAIL) |
| 141 | XXE file read | outside XML goes through `defusedxml` or lxml with `resolve_entities=False` (lxml ≥ 6.1.0, CVE-2026-41066); Python's ElementTree is used only on fixed trusted feeds | eng_check XXE-ENTITIES (FAIL) |
| 142 | WebSocket hijacking (CWE-1385) | a WebSocket server checks Origin against an allow-list and signs in before the upgrade | eng_check WS-ORIGIN (FAIL); none today |
| 143 | Unicode username takeover (Spotify, 2013) | a name or email that identifies a person is canonicalised once (trim, lowercase, NFKC) and must equal its own canonical form; recovery uses the stored address, never the typed one | manual (no usernames today; emails come from verified payment pages) |

### Checked 19 Dec 2026: Akhil's reel "10 things to tell Claude before you ship your app" (Braxton Bruzzy, Facebook)
Each of the ten prompts was matched to the rows above; one gap was found and closed (A504). Note: `00-hq/research/reel-ship-security-2026-12-19.md`.
1 hide API keys → 4, 98, 101 · 2 protect admin routes → 5, 6 (+ eng_check login row) · 3 proper authentication → 5, 127, 131 · 4 users see only their own data → 6, 89, 97, 135 · 5 lock down the database → 97, 123, 135, 30 · 6 rate limiting → 2 · 7 validate every input → 7, 31, 39 · 8 leaked secrets in git → quality.yml gitleaks (whole history) + TruffleHog (new commits) · 9 update risky dependencies → 33, **was npm only; now Python too (A504)** · 10 full security audit → 124–143 pen-test rows, Nuclei weekly (A179), AgentShield, ZAP (A313).

### Added 22 Dec 2026: Akhil's reel "16-step anti-clone checklist" (Spillin AI, Facebook, shared 20 Dec)
The reel: an AI agent can rebuild a vibe-coded app from its live site, so ship only the front; "nothing makes an app
impossible to copy". Each of its 16 items was matched to the rows above; two gaps became rows 144-145. Sources and the
per-item check: `00-hq/research/reel-anti-clone-2026-12-22.md`.

**Already covered (reel item → row):** business logic on the server → 39 · paid features checked on the server → 117
(kit and app unlocks are server-signed; Tab Lifeboat Pro needs a licence signed by Kalpa, `04-extensions/src/lib/licence.ts`) ·
AI prompts and API keys out of the front → 3, 4, 98, 101 (prompts live in Netlify functions) · public source maps off → 121
(+ 144) · comments and debug logs out → 121 (no `console.log` in site scripts; the few HTML comments are layout notes) ·
admin and unreleased features out of shipped code → 5, 6, 55 ("opens soon" offers ship a name and price only) · every API
route behind sign-in → 5, 6 (public routes such as the website chat are public on purpose and rate-limited) · rate-limit
the API → 2, 134 · cap the data one request returns → 111 · hide internal API docs → 62 (none published) + 144 · decoys
only slow a cloner → not used · terms that ban copying and scraping → legal pages (A521) · copyright notice → site footer
"© 2026 Kalpa Labs" · dated commits as proof → GitHub history · trademark the name → Akhil's call (₹4,500 per class
e-filed for an individual or small enterprise, IP India fee table) · final clone test → 145.

| # | Item | Kalpa rule | Status |
|---|---|---|---|
| 144 | Nothing Internal in a Deploy | a published folder carries only what visitors need: no notes (`*.md`), tests, build config, source maps (`.map` or a `sourceMappingURL` line), internal API docs (`openapi.json`, `/api/docs`); Vite `sourcemap` stays `false` (`'hidden'` still writes `.map` files, so delete them before upload) | eng_check FAIL (inline maps, Next.js production maps) + `pentest_live.py` after every deploy + `netlify.toml` 404 rules + `DEPLOY-SITE.md` deletes `*.md` |
| 145 | Clone Test | before a product's Depth item is ticked, a fresh free-model agent gets only the live URL and is asked to rebuild it; it must get only the front: no prompts, prices logic, unlock keys, admin screens or customer data. Findings become roadmap items | manual, per product |
| 146 | Owner Admin Page | any world where customers sign in or hold a paid unlock gets one admin page that only Kalpa admins open, checked on the server on every call (a hidden link or a front-end check is not a lock; OWASP A01:2025). It shows the 12 items of `00-hq/research/reel-admin-page-12-2026-12-23.md`: every customer, the day they joined, last seen, plan or last bill, a search bar, a read-only "see what they see" view, sign-in help, refund, block, errors with who hit them, a feature off switch (147) and a log of every admin action written before the action (102). It never shows a password, a full card or bank number, or a full phone number | BotBhai admin (A132): 1, 2, 4, 5, 6, 9, 10, 12 done; 3 last login, 7 sign-in help, 11 off switch missing; 8 refunds stay in the Razorpay dashboard. Site worlds keep no buyer accounts (the payment company keeps buyer data): sales ledger + payment dashboards, see the note |
| 147 | Feature Off Switch Without a Deploy | each risky feature (AI chat replies, a checkout, uploads, messages the system sends) has an off switch Akhil can flip in one step without a new deploy (Fowler, "Feature Toggles": an ops toggle that needs a release is no use in an incident). A switch that can't be read leaves the feature as it last was, every flip is written to the audit log, and the off state shows customers a plain "paused for now" message, not an error | missing: today's switches (`KIT_SALES`, `APP_DODO_ON`) are Netlify env vars that only change on the next deploy; BotBhai has a per-salon pause only |

### Checked 22 Dec 2026: Akhil's reel "Vibecoders need to run this before deploying your app" (Zach McGriff, Facebook)
DevTools key search ("sk-") → row 4: the eng_check key pattern now also catches `sk-or-v1-`, `sk-proj-` and `sk-ant-` keys,
and `pentest_live.py` checks the live page and scripts for keys after every deploy (A523). Strix AI pen test → row 107,
trial A524. Note: `00-hq/research/reel-strix-four-repos-2026-12-22.md`.

### Checked 23 Dec 2026: Akhil's reel "12 things to build before your first user signs up" (Mindset Affiliates, Facebook)
List of users → 146 · joined date → 146 · last login → 146 · plan → 146 · search bar → 146 · read-only view as user → 146 +
102 (logged first) · password reset button → 146 + the normal-user test "a password reset mail" · refund button → 146 +
Payments cases 10, 11 (a refund ends the unlock) · block button → 146 + 96 · every error and who hit it → 146 + 13, 102 ·
switch that turns a feature off → 147 (row 55 Feature Flags stays for gradual roll-outs) · log of everything you changed →
102 · "only my account, checked on the server" → 5, 6, 96 + hacker test 1 · "never show passwords or full card numbers" →
146 + 99. Note: `00-hq/research/reel-admin-page-12-2026-12-23.md`.

### Checked 24 Dec 2026: Akhil's reel "15 reasons your form is losing leads" (Mindset Affiliates, Facebook)
It has its own standard, `FORM-CHECKS.md` (15 rows, `00-hq/tools/form_check.py`). It also corrects how rows 7, 9 and 122 are
met: a hidden bot trap must not carry a name browsers fill in, and a filled trap must never drop a real person in silence.
