# Engineering checks: extension

Standard: `00-hq/design/ENGINEERING-CHECKS.md` (147) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).
Machine rows come from `python3 00-hq/tools/eng_check.py extension --md`; the rest are filled by hand.

## Automatic checks

| Check | Result | Note |
|---|---|---|
| target=_blank has rel=noopener | PASS |  |
| Encryption in Transit (no http:// links) | PASS |  |
| Secrets Management (no keys in browser code) | PASS |  |
| XSS sinks (innerHTML/eval with variables) | PASS |  |
| Pagination + Limits (every list read has limit= or pages) | PASS | no unbounded list reads |
| Failover (AI calls fall back to another model or a fixed reply) | PASS | no AI calls |
| Graceful Degradation (browser fetch failures are caught) | PASS | 1 file(s) call the server, all catch errors |
| Performance Budgets (page + JS < 250 KB) | PASS | index.html: 30 KB |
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
| 1 | Load Balancing | not relevant: no server; it runs inside each user's browser |
| 2 | Rate Limiting | done: Drive calls back off on 429/5xx (lib/drive.ts); usage events batch with 5 min→6 h backoff (lib/telemetry.ts); no public endpoint to rate-limit |
| 3 | Environment Variables | done: build settings WXT_GOOGLE_CLIENT_ID and WXT_LICENCE_PUBLIC_KEY (both public values) come from the build environment, not code |
| 4 | Secrets Management | auto: PASS |
| 5 | Authentication | done (12 Dec 2026): Pro needs a licence key signed by Kalpa Labs (ECDSA P-256), checked offline (lib/licence.ts); Google Drive uses Chrome's own sign-in (identity API) |
| 6 | Authorization | done: Pro features check plan() in the background on every message (cleanup, timeline, Drive, daily file); a hand-set "plan" flag no longer counts (e2e) |
| 7 | Input Validation | done: every message is checked by lib/messages.ts (known type, field types, size caps); imports capped at 20 MB, 20,000 tabs, 1,000 sessions, URL 8,192 chars (lib/model.ts CAPS) |
| 8 | HTTP Status Codes | done: Drive client reads status codes (401 refresh once, 429/5xx retry, 403 rate-limit reasons) (lib/drive.ts) |
| 9 | Error Handling | done: errors become plain sentences (errorText, LICENCE_TEXT, Drive errors named offline/signed-out/quota/busy); a failed import or edit changes nothing (one IndexedDB transaction) |
| 10 | Automated Testing | done: 177 unit tests (vitest), e2e in real Chromium (save/restore, upgrade, load, a11y, i18n, screens) run in Kalpa quality |
| 11 | Database Indexing | done: IndexedDB indexes createdAt and kind (lib/store.ts) |
| 12 | Database Migrations | done: IndexedDB versioned upgrade v1→v2 (trash store); e2e upgrade test from the previous store version (tests/e2e/upgrade.e2e.mjs) |
| 13 | Backups | done: backup file (manual, Pro daily), Pro Google Drive backup, auto-snapshots every 5 min; restore round trip tested |
| 14 | Caching | not relevant: no server responses to cache; licence check cached for 1 hour in memory |
| 15 | CDNs | not relevant: nothing served; the extension is installed from the Chrome Web Store |
| 16 | Logging | done: background errors kept as named states (lastDriveError, health badge); no personal data logged |
| 17 | Monitoring | done: health() badge + title say when auto-save hasn't run; opt-in usage counts (PostHog EU, allow-listed events only) |
| 18 | Timeouts | done: Drive calls and usage posts have timeouts (AbortController) (lib/drive.ts, lib/telemetry.ts) |
| 19 | Exponential Backoff | done: Drive 1 s/2 s/4 s + jitter, honours Retry-After; usage posts 5 min doubling to 6 h |
| 20 | Idempotency | done: restore and Drive restore never double sessions (ids checked); imports show a preview first |
| 21 | Circuit Breakers | not relevant: one outside service (Drive), already gated by retry limits and hourly retry |
| 22 | Reverse Proxies | not relevant: no server |
| 23 | API Gateways | not relevant: no server |
| 24 | Docker | not relevant: no server; builds run in GitHub Actions |
| 25 | CI/CD | done: Kalpa quality workflow runs compile, lint, unit, e2e, screens, store and site checks on every push |
| 26 | Message Queues | not relevant: no server; the background serialises its own queue writes (serial() in background.ts) |
| 27 | HTTPS / TLS | done: only https:// endpoints (Google APIs, PostHog EU); CSP connect-src lists them |
| 28 | Session Management | not relevant: no login session of our own; Drive tokens are held by Chrome's identity API |
| 29 | Two-Factor Authentication | not relevant: no accounts of our own |
| 30 | SQL Injection | not relevant: no SQL; IndexedDB with structured keys |
| 31 | XSS (Cross-Site Scripting) | done: no innerHTML/eval with user data (eng_check auto PASS); imported HTML parsed with DOMParser; links must be http/https (lib/model.ts) |
| 32 | CSRF | not relevant: no web forms posting to a server; messages only accepted from our own pages (fromUs in lib/messages.ts) |
| 33 | Dependency Vulnerabilities | done: npm audit (high/critical fails) runs on every package-lock.json in Kalpa quality (A311); versions pinned |
| 34 | Principle of Least Privilege | done: tabs, tabGroups, alarms, storage, unlimitedStorage, contextMenus, favicon only; downloads and identity are optional and asked only when a Pro user turns that feature on; no host permissions, no content scripts |
| 35 | Race Conditions | done: queue writes serialised; edits in one IndexedDB transaction with a version check (v) so an edit made on a stale page is refused |
| 36 | Connection Pooling | not relevant: no database server |
| 37 | Database Normalization | done: one record per session (windows → tabs, groups); no duplicated fields |
| 38 | Soft Deletes | done: Delete moves a session to Recently deleted for 7 days (TRASH_DAYS) before it is removed |
| 39 | Data Validation on the Server | not relevant: no server; the same checks run in the background before any write (row 7) |
| 40 | File Upload Security | done: import files: type by content, 20 MB cap, parsed as text only; nothing executed (lib/importers.ts) |
| 41 | Webhooks | not relevant: no webhooks |
| 42 | Background Jobs | done: chrome.alarms for snapshots (5 min), daily file and Drive (hourly); each run is idempotent |
| 43 | Cron Jobs | done: same alarms; a missed alarm runs at the next wake (health badge shows if it stopped) |
| 44 | Cache Invalidation | done: licence cache cleared when a new key is set; status re-read on every page open |
| 45 | Read Replicas | not relevant: no database server |
| 46 | Horizontal vs Vertical Scaling | not relevant: no server |
| 47 | Stateless Services | not relevant: no server |
| 48 | Health Checks | done: health() checks the last snapshot time and shows it on the toolbar badge/title |
| 49 | Graceful Shutdown | done: MV3 service worker can stop any time; all state is in storage, nothing only in memory except caches |
| 50 | Alerting | partly: since 2.6 the extension sends an opt-in `error` event (part + fixed reason word, lib/telemetry.ts failWord). The PostHog alert on a spike of that event is not set up yet: it is an outside change that waits on Akhil's yes. Until then: store reviews + feedback form |
| 51 | Distributed Tracing | not relevant: single process, no services to trace |
| 52 | Structured Logging | done: usage events are fixed names + bucketed numbers (lib/telemetry.ts clean()) |
| 53 | Error Tracking | done (2.6): opt-in `error` event for failed snapshots, Drive backup, Drive sync and the daily file, with a part name and a fixed reason word only (failWord, tests/pay.test.ts); feedback reports scrubbed (cleanFeedback). Before 2.6 this row said done but no error was counted. Nothing is sent without the user's yes |
| 54 | Uptime Monitoring | not relevant: no server to monitor; the policy site is static on GitHub Pages and checked by smoke.yml |
| 55 | Feature Flags | done: Pro features gated by plan(); Drive card hidden until a client id is in the build |
| 56 | Staging Environments | done: unpacked dev build + e2e in Chromium before any store upload; store release needs Akhil's go |
| 57 | Infrastructure as Code | not relevant: no infrastructure; build config is code (wxt.config.ts) |
| 58 | Code Review | done: changes go through PRs with Kalpa quality checks |
| 59 | Branching Strategies | done: feature branches → PR → main |
| 60 | Semantic Versioning | done: package.json version (2.6.0) → store version; release notes in store/ |
| 61 | API Versioning | done: message types are a fixed allow-list; backup file has a version field (lib/backup.ts) |
| 62 | API Documentation | done: lib files carry plain-English headers; DEPTH.md maps features to code and tests |
| 63 | Unit vs Integration vs End-to-End Tests | done: unit (vitest) + integration (fake IndexedDB) + e2e (real Chromium) |
| 64 | Load Testing | done: load e2e with 1,000-tab fixtures and 20,000-tab caps (tests/e2e/load.e2e.mjs) |
| 65 | Debugging | done: named errors and e2e screenshots on failure |
| 66 | Profiling | done: performance budget auto PASS; history thinning keeps ~160 snapshots instead of 26,000 |
| 67 | Time Zones | done: times stored as ms UTC, shown in the user's local time and language |
| 68 | Character Encoding | done: UTF-8 everywhere; Telugu/other scripts in titles and paths kept as typed (lib/model.ts URL gate) |
| 69 | Concurrency | done: row 35 |
| 70 | Async / Await | done: async/await with every promise awaited or caught (Biome lint) |
| 71 | Memory Leaks | done: listeners registered once at start; caches bounded (licence 1 entry, queue QUEUE_MAX) |
| 72 | Cost Monitoring | not relevant: free: no paid services; PostHog EU free tier for opt-in counts |
| 73 | Disaster Recovery | done: backup file + Drive restore on any computer; Recently deleted for 7 days |
| 74 | Data Privacy (GDPR) | done: data stays on the computer; opt-in insights only; privacy policy (Limited Use) on the site; delete on request |
| 75 | Accessibility | done: a11y e2e (tests/e2e/a11y.e2e.mjs); labels on every control |
| 76 | Mobile Responsiveness | done: options page checked at 390 px and 1280 px, light + dark (screens e2e) |
| 77 | Performance Budgets | auto: PASS |
| 78 | Technical Debt | done: DEPTH.md lists what is left (Firefox run test A111, Drive OAuth client, licence sale) |
| 79 | Reading Documentation | done: Chrome docs cited with dates in wxt.config.ts comments |
| 80 | Reading Error Messages | done: errors shown in plain words, with the next step |
| 81 | Content Security Policy | done: extension_pages CSP: script-src 'self', object-src none, connect-src only Google Drive + PostHog EU (wxt.config.ts) |
| 82 | Security Headers | not relevant: extension pages are not served over HTTP; the site has its own headers (eng-check-site.md) |
| 83 | Clickjacking | done: frame-ancestors via MV3 default; no web_accessible_resources, so sites can't frame our pages |
| 84 | SSRF | not relevant: the extension never fetches an address a user or site gives it |
| 85 | Open Redirects | not relevant: no redirects; restored tabs open only http/https addresses |
| 86 | Path Traversal | not relevant: no file paths; the daily backup file name is fixed (Downloads/Tab Lifeboat) |
| 87 | Command Injection | not relevant: no shell |
| 88 | Mass Assignment | done: checkMsg copies only known fields into a fresh object ("__proto__" can't pass) |
| 89 | IDOR | not relevant: one user per browser profile; no shared records |
| 90 | Brute Force Protection | not relevant: no login of our own; licence keys are signatures, so guessing can't produce one (2^128 work) |
| 91 | Account Lockout | not relevant: no accounts |
| 92 | Password Reset Flows | not relevant: no passwords |
| 93 | Magic Links | not relevant: no email login |
| 94 | Passkeys | not relevant: no login |
| 95 | Single Sign-On (SSO) | not relevant: Google sign-in only for the user's own Drive, via Chrome identity |
| 96 | Role-Based Access Control | done: two roles, free and Pro, decided only by a verified licence or the trial |
| 97 | Row-Level Security | not relevant: no shared database |
| 98 | API Keys | done: no secret keys in the extension (auto PASS); only the public licence key and public OAuth client id |
| 99 | Token Expiration and Refresh | done: Drive token refreshed once on 401 by Chrome identity; timed licences end at exp + 3 days |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | not relevant: no cookies |
| 101 | Secret Rotation | done: licence private key lives only with Akhil (file or GitHub secret); a new key pair can be issued with tools/licence.mjs keygen |
| 102 | Audit Logs | not relevant: single-user local data; Recently deleted keeps 7 days of deletions |
| 103 | Encryption at Rest | not relevant: data stays in the user's own browser profile, which Chrome/OS protect; Drive copies are in the user's own Drive |
| 104 | Encryption in Transit | auto: PASS |
| 105 | Hashing vs Encryption | done: licence uses signatures (not encryption); no passwords stored |
| 106 | Salting | not relevant: no passwords stored |
| 107 | Penetration Testing | done: hacker checklist 12 Dec 2026 (00-hq/audit/hacker-checklist-2026-12-12.md): message spoofing, fake Pro, XSS, imports |
| 108 | Multiple Servers / Redundancy | not relevant: runs inside the user's browser, no server |
| 109 | Auto Scaling | not relevant: no server |
| 110 | Sharding | not relevant: data stays in the browser (chrome.storage) and the user's own Drive |
| 111 | Pagination + Limits | done: no list reads (eng_check 111 PASS) |
| 112 | Failover | not relevant: no AI calls |
| 113 | Graceful Degradation | done: Drive backup errors are caught and named (offline, signed-out, quota, busy); the extension keeps saving tabs locally and retries in an hour (src/lib/drive.ts) |
| 114 | Email Normalisation | auto: PASS |
| 115 | Real Names | auto: PASS |
| 116 | Phone Photo Uploads | auto: PASS |
| 117 | Payment After Lost Signal | missing: Pro not on sale yet; pick the payment provider first, then a server-side check |
| 118 | Delete Account and Data | done: snapshots deletable; uninstalling removes local data |
| 119 | Relay and Alias Emails | auto: PASS |
| 120 | CORS Lockdown | auto: PASS |
| 121 | Debug Mode Off in Production | auto: PASS |
| 122 | Bot Check on Public Forms | not relevant: no public form |
| 123 | Private Storage Buckets | not relevant: no server storage |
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
| 146 | Owner Admin Page | not relevant: the extension has no server or accounts; licences are handled by the shared licence server in 00-hq (its own check) |
| 147 | Feature Off Switch Without a Deploy | not built on purpose: a remote switch means the extension fetches config, which the no-remote-code rule and the AsiaCCS 2024 finding argue against; each restore point trigger has its own off setting for the person; the Someday card can be hidden per day ("Not now") or per page ("Done with it"), with no full off switch yet |

## 2.0 to 2.2 additions (triple check, 12 Dec 2026)
- Input validation: every new message type (rest, archive, snooze, group, sync, spaces, diff, restore mode) is in the allowlist in `lib/messages.ts` and checks its own values (choices lists, name rules); a made-up choice is refused (tested in `v2.e2e.mjs`).
- Limits: snoozed tabs 500, spaces 12 (Free 3), What changed? list 200, remembered passphrases 5, sync tombstones 2,000, tab rest 200 per run, group by site 20 groups per window.
- Concurrency: one space switch, one restore, one Drive run and one sync at a time; snooze list changes go one at a time.
- Graceful degradation: sync and Drive without Google sign-in do nothing and say so; restoring 100 tabs keeps 99 asleep (tested in a real browser, 5.3 s).
- Data safety: switching spaces never closes a tab it could not save (local files, settings pages; bug found and fixed 12 Dec 2026).
- Updates: CI now updates real saved data from the store version (0.7.0) and from 2.1 to this build (`upgrade.e2e.mjs`).

## 2.3 additions (17 Dec 2026)
- Input validation: `note-set` is in the message allowlist with the usual size caps; notes and tags are cleaned on save and again on every backup or sync read (`lib/notes.ts`), so a hostile backup file can't plant control characters, objects or 1,000 tags.
- Output: notes and tags are set with textContent and marked translate="no"; Markdown export escapes them.
- Concurrency: a note edit carries the session's version like Rename, so an older page can't overwrite a newer edit.
- No new permission, no network call; the welcome page opens once, on a fresh install, never on an update.

## 2.8 additions (23 Dec 2026, Pro rebuild: `research/tab-lifeboat-pro-research-2026-12-23.md`)
- Input validation: 6 new message types (`points-*`, `someday-*`) are in the allowlist in `lib/messages.ts`; settings are read from own fields only (a `__proto__` payload can't set them), times must be HH:MM, the tab limit 10–2,000, keep 1–30 (capped by plan); Someday "done" takes only http(s) addresses (unit tests in `tests/v28-points.test.ts`).
- Data integrity: every restore point is sealed (SHA-256 of its tabs), read back after the write and test-restored through the backup format; a mismatch is reported ("Needs a look"), never dropped. Backup files carry the seals and the restore preview counts sessions that changed. Tested with a copy damaged on disk in real Chrome (`tests/e2e/v28.e2e.mjs`).
- Limits: restore points Free 3 / Pro 30, "done" Someday list 500, one restore point at a time (serial), tab-limit point fires once and re-arms below 90%.
- Encryption: the locked backup file uses the existing `lib/vault.ts` (AES-GCM-256, PBKDF2-SHA-256 600,000 rounds, random salt and IV) in the page; the passphrase is never stored or sent; a wrong passphrase gets a plain sentence (GCM tag check). No new library.
- Security: `tests/v28-security.test.ts` fails CI on any new permission, content script, host access, web-accessible resource, `eval`/remote import, or an unpinned runtime dependency. `SECURITY.md` gives the contact. Scroll restore was not built because it needs access to every site.
- Tidy code: new code is in new files under 300 lines; `background.ts`, `options/main.ts` and `popup/main.ts` did not grow (usage events and the backup-file card moved out). New strings live in `lib/locales/v28-*.ts` for all 12 languages (the big locale files may only shrink).
- Not checked here: the real-Chrome tests could not run in this build session (no Chromium download allowed); they run in CI on the PR.
