# PinVeil standards audit · 23-24 Dec 2026

Every row of every standard in the common brief, for PinVeil (pages `08-microapps/pinveil`, server `00-hq/site/netlify/functions/_pinveil`).
PASS = meets it (evidence named). FIXED = failed before this rebuild, fixed now (commit). N/R = not relevant, with why. PLATFORM = Netlify provides it.
NOT RUN = needs the live site or Akhil (said which). No row is left FAIL.

Machine checks run 24 Dec 2026: `eng_check.py pinveil` 28 pass / 0 warn / 0 fail; `polishcheck.mjs` PinVeil 8/8 clean; `test_seo.py` PASS;
`launch20.py` on index, docs, dashboard, admin, status, privacy: 0 fail, 0 warn; `test_project_docs.py` 4 passed; attack scripts 64/64 blocked;
`npm audit --omit=dev` (server) 0 vulnerabilities.

## Engineering checks (147)
Source: `00-hq/design/ENGINEERING-CHECKS.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Load Balancing | PLATFORM | Netlify Functions + CDN spread load; no own servers |
| 2 | Rate Limiting | PASS | 240 req/min per IP, 60 sessions/min per project, 10 sign-ups/h per IP, 20 test/resend webhooks/min, 10 wrong admin tokens per 15 min (`pin.mjs` LIMITS, `admin.mjs`); tests in `pinveil-v2-api`, `-admin` |
| 3 | Environment Variables | PASS | `PINVEIL_SECRET`, `PINVEIL_ADMIN_TOKEN` read from env only; `.env.example` lists names (4b2648d) |
| 4 | Secrets Management | PASS | no secret in the repo or the browser; server keys derived from PINVEIL_SECRET; gitleaks + TruffleHog in CI |
| 5 | Authentication | PASS | dashboard: passkeys only (WebAuthn, user verification required); business API: hashed secret keys; admin: token on every call |
| 6 | Authorization | PASS | every project route checks ownership (404 otherwise); admin routes token-gated; tests `pinveil-v2-dash` isolation, `-admin` lock |
| 7 | Input Validation | PASS | strict patterns for user, PIN, ids, origins, URLs; body caps 2 KB (passkeys 16 KB, unlock 1 KB); `pinveil-v2-fuzz` |
| 8 | HTTP Status Codes | PASS | 400/401/402/403/404/409/410/413/415/423/429/503 with `{error:{code,message}}` (spec/API.md) |
| 9 | Error Handling | PASS | plain-sentence errors with recovery buttons; unexpected errors give a short 500, logged by route pattern and now kept for the admin page (ebbc442) |
| 10 | Automated Testing | PASS | 31 jsdom + 86 server tests + 64 attack scripts + 25 SDK tests run here; Playwright in CI |
| 11 | Database Indexing | PASS | every lookup by key (`key/<sha>`, `orig/<sha>`, `cred/<sha>`, `acct/<env>/<hmac>`), no scans on hot paths |
| 12 | Database Migrations | N/R | Netlify Blobs are schemaless JSON; records carry a version `v` |
| 13 | Backups | FIXED | was missing: admin 'Download backup' (accounts, projects, key indexes, PIN hashes) + `dev/restore-backup.mjs`, never overwrites newer data (ec16a67) |
| 14 | Caching | PASS | ETag/304 on polled dashboard routes; static assets cached by Netlify |
| 15 | CDNs | PLATFORM | Netlify CDN |
| 16 | Logging | PASS | one line per error: route pattern + short text; never bodies, PINs, taps, tokens or end-user ids (pen test F12) |
| 17 | Monitoring | NOT RUN | /health + live status page built; health-checks.json says add a check only once live, so it is a launch step (ROLLBACK 4b) |
| 18 | Timeouts | PASS | browser calls time out (10 s, taps 8 s, backup 30 s); webhook deliveries time out |
| 19 | Exponential Backoff | PASS | GET retries with backoff + jitter (api.js); webhooks retry 5 times with jitter; 429 waits retry_after_s |
| 20 | Idempotency | PASS | taps carry their step (replays refused), verify answers once, one payment upgrades one account (17dd36c) |
| 21 | Circuit Breakers | PASS | webhook endpoints that fail back off and stop on 410; webhook sending can be paused (switch) |
| 22 | Reverse Proxies | PLATFORM | Netlify edge |
| 23 | API Gateways | N/R | one function, one route prefix |
| 24 | Docker | N/R | serverless, no containers |
| 25 | CI/CD | FIXED | PinVeil ran only in its own workflow; now also a `pinveil` job in quality.yml with unit, server, attacks, SDK and Playwright (d351bb2) |
| 26 | Message Queues | PASS | webhook retry queue `whq/` with 60 s leases (`processQueue`) |
| 27 | HTTPS / TLS | PLATFORM | HTTPS only; HSTS on the company site |
| 28 | Session Management | PASS | 12 h `__Host-` cookie backed by a server record, sign-out deletes it; paused accounts refused (ebbc442) |
| 29 | Two-Factor Authentication | PASS | passkeys are possession + device biometric/PIN (phishing-resistant MFA, NIST AAL2+) |
| 30 | SQL Injection | N/R | no SQL |
| 31 | XSS (Cross-Site Scripting) | PASS | no innerHTML anywhere (static review); hostile incident text renders as text (live.test.js) |
| 32 | CSRF | PASS | `X-PinVeil-CSRF: 1` + Origin check on every dashboard change; admin uses a Bearer header |
| 33 | Dependency Vulnerabilities | FIXED | deps pinned in lock files, pages load no third-party code; added `npm audit --omit=dev --audit-level=high` for the server packages to the pinveil CI job |
| 34 | Principle of Least Privilege | PASS | business keys scoped per project and mode; publishable keys only for browser routes and allowed origins |
| 35 | Race Conditions | PASS | compare-and-swap on every shared record; 40 entries at once counted exactly (ff4b492) |
| 36 | Connection Pooling | N/R | no database connections |
| 37 | Database Normalization | N/R | key-value store |
| 38 | Soft Deletes | N/R | deletes are real (erasure is the point); backups cover mistakes |
| 39 | Data Validation on the Server | PASS | all decisions on the server: PIN check, plan limits, unlocks |
| 40 | File Upload Security | N/R | no uploads |
| 41 | Webhooks | FIXED | signed Standard Webhooks with retries existed; added the live delivery log in the dashboard, 'Send again' and 'Send test event' answers (WIP finished, 9b9fbb6) |
| 42 | Background Jobs | PASS | retries and bulk deletes after the reply (waitUntil) |
| 43 | Cron Jobs | PASS | cleanup sweep runs with traffic every 30 s (`maintain`) |
| 44 | Cache Invalidation | PASS | writes bump `v`, so ETags change; switches cache 10 s |
| 45 | Read Replicas | N/R | not needed at this scale |
| 46 | Horizontal vs Vertical Scaling | PLATFORM | Netlify scales functions |
| 47 | Stateless Services | PASS | no state in memory that matters; shared counters in Blobs |
| 48 | Health Checks | PASS | `GET /health`: store, secret, webhook backlog; status page shows it |
| 49 | Graceful Shutdown | PLATFORM | functions end per request |
| 50 | Alerting | NOT RUN | alerting comes with the health-checks entry at launch (see 17) |
| 51 | Distributed Tracing | N/R | single function |
| 52 | Structured Logging | PASS | JSON lines |
| 53 | Error Tracking | FIXED | was missing: errors kept 14 days with the customer who hit them, on the admin page (ebbc442, 039587d) |
| 54 | Uptime Monitoring | NOT RUN | status page polls every 30 s; outside uptime check at launch (see 17) |
| 55 | Feature Flags | FIXED | was missing: switches for sessions, sandbox, sign-ups, webhooks without a deploy (ebbc442) |
| 56 | Staging Environments | NOT RUN | not deployed; Netlify deploy previews when it is |
| 57 | Infrastructure as Code | PASS | netlify.toml + workflows in git |
| 58 | Code Review | PASS | Akhil merges after review; nothing pushed by this rebuild |
| 59 | Branching Strategies | PASS | feature branch `rebuild/pinveil-2026-12-23` |
| 60 | Semantic Versioning | PASS | API 2.1.0, SDK 0.2.0, changelog page |
| 61 | API Versioning | PASS | `/pinveil/api/v1` |
| 62 | API Documentation | PASS | docs/api.html + spec/API.md (billing, deletion, admin added, b0bbfbe) |
| 63 | Unit vs Integration vs End-to-End Tests | PASS | unit (SDK), integration (handler + fake Blobs), end-to-end (Playwright e2e + flows) |
| 64 | Load Testing | FIXED | was missing for PinVeil: in-process load/race test (40 at once, p95 ~0.17 s server work) (ff4b492); live load test after launch |
| 65 | Debugging | PASS | fake API, fake clock, local dev server `dev/server.mjs` |
| 66 | Profiling | PASS | budgets checked (53 KB page); no hot loops; ETag cuts polling |
| 67 | Time Zones | PASS | stored in UTC, shown in the visitor's zone (`S.time`) |
| 68 | Character Encoding | PASS | UTF-8; names like "Asha's Café" tested |
| 69 | Concurrency | PASS | CAS retries with jitter; concurrency test |
| 70 | Async / Await | PASS | every promise has a catch (eng_check) |
| 71 | Memory Leaks | PASS | pollers stop on view change, sign-out, hidden tab; pads destroyed on `pagehide` |
| 72 | Cost Monitoring | PASS | free tiers only; per-plan caps; test keys capped 10,000 a month |
| 73 | Disaster Recovery | FIXED | was missing: backup + restore script + rollback section 4b (ec16a67) |
| 74 | Data Privacy (GDPR) | PASS | privacy page; minimal data (business name, passkeys; end-user ids keyed hashes); in-product erasure (b0bbfbe) |
| 75 | Accessibility | PASS | 44 px, labels, live regions, focus order, reduced motion, 'Use another way' (WCAG 2.2 SC 3.3.8); the FAQ says what blind users can't do |
| 76 | Mobile Responsiveness | PASS | 390 px light + dark Playwright runs (app.browser.js, flows.browser.js) |
| 77 | Performance Budgets | PASS | index.html 53 KB (eng_check) |
| 78 | Technical Debt | FIXED | the first run's half-finished dashboard live-events work completed and its hanging test fixed (9b9fbb6) |
| 79 | Reading Documentation | PASS | research note cites each standard's own page |
| 80 | Reading Error Messages | PASS | plain error messages with codes |
| 81 | Content Security Policy | PASS | CSP meta on every page without 'unsafe-inline'; HQ header for /pinveil/* (attacks ST15/ST16) |
| 82 | Security Headers | PASS | nosniff, no-referrer, frame-ancestors none, HSTS |
| 83 | Clickjacking | PASS | X-Frame-Options DENY + frame-ancestors 'none' |
| 84 | SSRF | PASS | webhook URLs https + public hosts only, DNS checked at connect (pen test F1/F2) |
| 85 | Open Redirects | PASS | no redirects built from input |
| 86 | Path Traversal | PASS | no file paths from input |
| 87 | Command Injection | PASS | no shell |
| 88 | Mass Assignment | PASS | only named fields read; owner, plan and ids set by the server |
| 89 | IDOR | PASS | random ids + ownership checks; others' projects answer 404 |
| 90 | Brute Force Protection | PASS | PIN: 5 free tries, then 30 s / 5 min / 1 h waits; sign-ups and admin tokens rate-limited |
| 91 | Account Lockout | PASS | PIN locks at 10 until the business unlocks (NIST 800-63B-4: at most 100) |
| 92 | Password Reset Flows | FIXED | no passwords; a lost passkey had no way back: one-time 30-minute sign-in help link from the admin page (ebbc442, 039587d) |
| 93 | Magic Links | N/R | no magic links |
| 94 | Passkeys | PASS | WebAuthn; adding a passkey needs a sign-in within 10 min (pen test F8) |
| 95 | Single Sign-On (SSO) | N/R | no SSO |
| 96 | Role-Based Access Control | PASS | owner vs Kalpa admin, checked on the server |
| 97 | Row-Level Security | N/R | no SQL database |
| 98 | API Keys | PASS | secret keys stored as SHA-256, shown once; publishable keys bound to allowed origins |
| 99 | Token Expiration and Refresh | PASS | dashboard 12 h; PIN sessions 3 min; pairing 60 s one use; sign-in help 30 min one use |
| 100 | Cookie Flags (HttpOnly, Secure, SameSite) | PASS | `__Host-` + HttpOnly + Secure + SameSite=Strict |
| 101 | Secret Rotation | PASS | roll secret keys and webhook secrets; live roll needs the project name typed |
| 102 | Audit Logs | FIXED | owner audit trail existed; admin log added, written before each admin action (ebbc442) |
| 103 | Encryption at Rest | PASS | webhook secrets AES-256-GCM; PINs salted + peppered hashes |
| 104 | Encryption in Transit | PLATFORM | HTTPS only |
| 105 | Hashing vs Encryption | PASS | PINs hashed (one-way); webhook secrets encrypted (needed to sign) |
| 106 | Salting | PASS | random salt per PIN record |
| 107 | Penetration Testing | PASS | pen test 22 Dec; 64 attack scripts all blocked (`security/attacks/run-all.mjs`) |
| 108 | Multiple Servers / Redundancy | PLATFORM | Netlify multi-instance; CAS keeps writes safe |
| 109 | Auto Scaling | PLATFORM | Netlify |
| 110 | Sharding | N/R | far below shard scale |
| 111 | Pagination + Limits | PASS | every list has a 1-100 limit and a cursor |
| 112 | Failover | PASS | no AI calls; pad says 'can't reach' and the business falls back (FAQ) |
| 113 | Graceful Degradation | PASS | fetch failures caught on every page (eng_check) |
| 114 | Email Normalisation | N/R | no email collected |
| 115 | Real Names | PASS | names with apostrophes, accents, Indian scripts accepted (`cleanName`) |
| 116 | Phone Photo Uploads | N/R | no uploads |
| 117 | Payment After Lost Signal | PASS | checkout's 'Check again' + restore by payment id; dashboard re-redeems on tab focus (7f337bb) |
| 118 | Delete Account and Data | FIXED | was 'write to support'; now 'Delete my account and data' with the name typed (b0bbfbe) |
| 119 | Relay and Alias Emails | N/R | no email collected |
| 120 | CORS Lockdown | PASS | CORS only for browser routes and allowed origins |
| 121 | Debug Mode Off in Production | PASS | no debug flags or source maps (eng_check) |
| 122 | Bot Check on Public Forms | PASS | sign-up needs a real passkey and is rate-limited; sandbox rate-limited per IP |
| 123 | Private Storage Buckets | N/R | no storage buckets |
| 124 | HTTP/2 Rapid Reset (CVE-2023-44487) | PLATFORM | Netlify HTTP/2 edge |
| 125 | Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") | N/R | no bcrypt |
| 126 | SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) | N/R | no SAML |
| 127 | nOAuth email spoof (Descope, Jun 2023) | N/R | no OAuth |
| 128 | GraphQL aliases and batching | N/R | no GraphQL |
| 129 | 2FA / one-time code replay (RFC 6238 §5.2) | PASS | pairing codes, session tokens, sign-in help links and payments usable once |
| 130 | ReDoS (catastrophic backtracking) | PASS | URL capped at 1,000 characters before any pattern |
| 131 | JWT algorithm confusion (alg none, RS256→HS256) | N/R | no JWT |
| 132 | HTTP request smuggling | PLATFORM | Netlify |
| 133 | Web cache poisoning | PASS | API answers no-store |
| 134 | Spoofed IP header | PASS | `context.ip` only |
| 135 | Views bypass RLS (Supabase linter 0010) | N/R | no database views |
| 136 | Math.random tokens | PASS | crypto random only (static review) |
| 137 | Timing attack on secret comparison | PASS | timingSafeEqual for keys, cookies, tokens, admin token |
| 138 | Padding oracle | N/R | AES-GCM, no CBC |
| 139 | Prototype pollution | PASS | no deep merge of outside JSON |
| 140 | Server-side template injection | N/R | no templates; DOM built with textContent |
| 141 | XXE file read | N/R | no XML |
| 142 | WebSocket hijacking (CWE-1385) | N/R | no WebSocket |
| 143 | Unicode username takeover (Spotify, 2013) | N/R | no usernames |
| 144 | Nothing Internal in a Deploy | FIXED | stage_apps.sh would have shipped spec, dev, security, examples, packages; now dropped, dry run passes the leak check (3f61697) |
| 145 | Clone Test | NOT RUN | needs the live URL; run after launch |
| 146 | Owner Admin Page | FIXED | was missing: admin page with all 12 items (ebbc442, 039587d, ec16a67) |
| 147 | Feature Off Switch Without a Deploy | FIXED | was missing: four switches, no deploy, logged; customers see 'paused for now' (ebbc442) |

## UX patterns (20)
Source: `00-hq/design/UX-PATTERNS.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Optimistic UI updates | PASS | origins list updates at once and rolls back if the save fails (dash.js); new event rows appear without waiting |
| 2 | Skeleton loaders | PASS | skeleton rows for events, deliveries, customers; chart skeleton; boot skeleton |
| 3 | Command palette | PASS | Ctrl/Cmd+K command menu in the dashboard |
| 4 | Persistent navigation | PASS | dashboard side/tab bar, docs nav, sticky header on every page |
| 5 | Loading and empty states | PASS | empty states with the next step (events, deliveries, timeline, customers, projects); busy labels while loading |
| 6 | Autosave | N/R | no long forms: each setting is one field saved by its own button; nothing to lose |
| 7 | Debouncing | PASS | live lists poll on a fixed interval with ETag; buttons lock while busy so double taps send once |
| 8 | Throttling | PASS | server rate limits answered with 'try again in N seconds'; pollers back off on 429 and errors |
| 9 | Smart form validation | PASS | inline validation on blur/input with aria-invalid (PIN, business name, origins, webhook URL, admin token) |
| 10 | Bulk actions | N/R | a business has 1-5 projects and a few keys; no lists long enough for bulk actions |
| 11 | Reusable data table | PASS | one table pattern (`.tbl`, data-th labels for phones) for events, deliveries, customers |
| 12 | Advanced filtering | PASS | events by type and by test/live; deliveries tab; admin search by name or id |
| 13 | Keyboard shortcuts | PASS | 1-4 switch views, Ctrl/Cmd+K, ? help; arrow keys on the pad |
| 14 | Tier-based UI indicators | PASS | plan card, 'Starter plan' tag on locked live webhooks, plan + end date in Billing (7f337bb) |
| 15 | Onboarding data capture | PASS | business name at sign-up (shown on the phone in Phone Veil); getting-set-up checklist |
| 16 | Referral and affiliate pages | N/R | no referral programme for PinVeil (not asked for) |
| 17 | Custom 404 page | PASS | custom 404.html with links home |
| 18 | Mobile-optimised layout | PASS | 390 px light + dark Playwright runs; tables become cards on phones |
| 19 | Destructive action protection | PASS | type the project name to roll/revoke live keys; type the account name to delete; confirm + reason to pause an account or a feature |
| 20 | Graceful error recovery | PASS | every error box has Try again; sandbox 'resting' recovers; checkout off / used / refunded explained |

## SEO checks (21)
Source: `00-hq/design/SEO-CHECKS.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | sitemap.xml | PASS | sitemap.xml (public pages only) |
| 2 | robots.txt | PASS | robots.txt disallows /phone, /dashboard/, /admin/ |
| 3 | No stray noindex | PASS | noindex only on dashboard, admin, phone (test_seo private list) |
| 4 | Canonical tag | PASS | canonical on every public page |
| 5 | Meta title | PASS | unique titles |
| 6 | Meta description | PASS | meta descriptions |
| 7 | One H1 | PASS | one H1 per page |
| 8 | Heading order | PASS | heading order (test_seo) |
| 9 | Alt text | PASS | alt text; decorative images alt="" |
| 10 | Schema markup | PASS | Organization, WebSite, SoftwareApplication with offers, FAQPage JSON-LD |
| 11 | Internal links | PASS | docs pager + nav, footer links |
| 12 | No broken links | PASS | test_seo link check |
| 13 | Compressed images | PASS | og.png compressed; fonts woff2/woff |
| 14 | Core Web Vitals | NOT RUN | needs the live URL (Lighthouse in CI covers the HQ site only) |
| 15 | Mobile layout | PASS | 390 px runs |
| 16 | HTTPS everywhere | PLATFORM | HTTPS on Netlify |
| 17 | Clean URL slugs | PASS | /docs/api, /docs/security, /status/ |
| 18 | og:image | PASS | og:image on public pages |
| 19 | Search Console | NOT RUN | Search Console verification is Akhil's (reminder already set for 24 Dec) |
| 20 | llms.txt | PASS | llms.txt (corrected Earphones claim, 3b7a816) |
| 21 | Favicon | PASS | icon.svg favicon |

## Design polish (17)
Source: `00-hq/design/DESIGN-POLISH.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Fewer alignment lines | PASS | polishcheck: 8/8 clean |
| 2 | Meta tags + preview image | PASS | meta tags + og.png |
| 3 | 24 fps or more | PASS | CSS/transform animations only |
| 4 | All shades the same hue | PASS | tokens from one hue family (tokens.css) |
| 5 | Buttons on one line | PASS | button labels on one line (white-space nowrap on segs) |
| 6 | Eased gradients | PASS | polishcheck clean |
| 7 | Slashed zeros in code | PASS | JetBrains Mono with slashed zero |
| 8 | Fade overlaps as a group | PASS | no stacked fades |
| 9 | Highlights stick out | PASS | one accent per view |
| 10 | Use the design system | PASS | Kalpa tokens + kui |
| 11 | Keep the focus ring | PASS | focus-visible rings kept (new billing/admin rules too) |
| 12 | Nothing scrolls sideways | PASS | no sideways scroll at 390 px (check()) |
| 13 | No thin small text | PASS | no text under 13 px at weight < 500 |
| 14 | Urgency in words | PASS | urgency in words ('paused', 'used up') not red alone |
| 15 | Full screens in svh | PASS | svh units where full height |
| 16 | Tint shadows on colour | PASS | tinted shadows (--night-shadow) |
| 17 | Hang the quote marks | N/R | no pull quotes on PinVeil pages |

## Motion (20)
Source: `00-hq/design/MOTION-20.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | 3D tilt | N/R | no 3D tilt: the pad must not move under a finger |
| 2 | Number pop-in | PASS | usage numbers update in place |
| 3 | Text state swap | PASS | button text swaps (Copy → Copied, Pause → Paused, busy labels) |
| 4 | Confetti burst | N/R | no confetti: a PIN pad should stay calm |
| 5 | Plus reveal | N/R | no plus reveals |
| 6 | Icon swap | PASS | theme sun/moon icon swap |
| 7 | Success check | PASS | verdict 'Unlocked' + timeline ok line |
| 8 | Avatar group hover | N/R | no avatars |
| 9 | Card stack hover | N/R | no card stacks |
| 10 | Error state shake | N/R | no shake: a shaking pad would show a camera which tap was wrong |
| 11 | Input clear with dissolve | N/R | PIN field clears without effects |
| 12 | Skeleton loader and reveal | PASS | skeleton → content |
| 13 | Text reveal | PASS | timeline rows fade in (tlIn), off with reduced motion |
| 14 | Shimmer text | N/R | no shimmer text |
| 15 | Organic shimmer | N/R | none |
| 16 | Dropdown menu morph | N/R | native selects |
| 17 | Toast open/close | PASS | toast in/out |
| 18 | Like button | N/R | no likes |
| 19 | Learn more hover | PASS | link hover underline |
| 20 | Checkbox check | PASS | checkbox ticks (secret stored, earphones in) |

## Launch exposure (20; same list as standards/launch-exposure-20)
Source: `00-hq/design/LAUNCH-20.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Privacy policy | PASS | privacy.html (PinVeil's own) + company privacy |
| 2 | Terms of service | PASS | company Terms linked from dashboard billing + footers |
| 3 | Refund policy | PASS | company Refunds linked from billing + footers |
| 4 | Cookie policy | PASS | Cookies linked in footers; only a strictly necessary sign-in cookie |
| 5 | Cookie consent banner | N/R | no analytics or non-essential cookies, so no banner |
| 6 | Check form consents | PASS | no pre-ticked boxes (launch20 0 fail) |
| 7 | Collect only needed data | PASS | business name + passkeys; end users only as keyed hashes |
| 8 | Audit third-party SDKs/scripts | PASS | no third-party scripts, fonts or analytics (site test) |
| 9 | Remove dark patterns | PASS | plain prices, no countdowns, cancel = simply don't renew |
| 10 | No hidden fees | PASS | 'The price shown is the price you pay'; no setup or per-seat fees |
| 11 | No fake reviews | N/R | no reviews shown |
| 12 | No unsupported claims | FIXED | Earphones claim '1 to 9, 6,561 PINs left' was out of date (server draws 0-9 since F3); corrected everywhere (3b7a816) |
| 13 | Alt text on every meaningful image | PASS | alt text (test_seo) |
| 14 | Colour contrast WCAG 2.2 AA | NOT RUN | contrast is measured in a browser by 00-hq/design/ui_audit.py (no Chromium here); colours are the Kalpa white-look tokens |
| 15 | Keyboard navigation | PASS | skip link, visible focus, one-tab-stop pad, no traps |
| 16 | Business details | PASS | Kalpa Labs name + support email; no street address (common brief) |
| 17 | Age consent for kids | N/R | businesses only; end users never give personal data to PinVeil |
| 18 | Unsubscribe link in every marketing email/message | N/R | no marketing email |
| 19 | License stock images/fonts/icons | PASS | OFL fonts with licence files in fonts/; QR code generator MIT (vendor/) |
| 20 | Data deletion option | FIXED | was email-only; in-product deletion now (b0bbfbe) |

## Anti-clone (16)
Source: `00-hq/standards/anti-clone-16-2026-12-22.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Business logic runs on the server | PASS | PIN check, plan limits, unlocks on the server |
| 2 | Paid features are unlocked by a server-signed key, never a browser flag | PASS | plans from server-checked signed unlocks (17dd36c) |
| 3 | AI prompts live in server functions, never in page scripts | N/R | no AI prompts |
| 4 | API keys only in GitHub/Netlify/Supabase secrets | PASS | keys only in Netlify env |
| 5 | No public source maps | PASS | no source maps (stage leak check) |
| 6 | No debug logs or secret-bearing comments in shipped files | PASS | no debug logs (eng_check) |
| 7 | Admin and unreleased features are not in shipped code | PASS | admin page holds no data or secrets; every admin route checks the token on the server, 404 when unset (Kalpa reading: covered by eng 5/6) |
| 8 | Every API route that reads private data needs sign-in; public routes are public on purpose | PASS | private routes need a cookie or key |
| 9 | Rate limits on every API | PASS | rate limits everywhere (eng 2) |
| 10 | Every list read is capped | PASS | lists capped (eng 111) |
| 11 | Nothing internal in a deploy | FIXED | stage now drops spec/dev/security/examples/packages (3f61697) |
| 12 | Terms forbid copying and scraping | PASS | company Terms forbid copying |
| 13 | Copyright line in the footer | PASS | © 2026 Kalpa Labs in footers |
| 14 | Dated commits on GitHub as proof of creation | PASS | dated commits |
| 15 | Trademark | NOT RUN | trademark is Akhil's call |
| 16 | Clone test | NOT RUN | clone test needs the live URL |

## Payment cases (19)
Source: `00-hq/design/PAYMENTS.md`.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Paid, first time | PASS | checkout's success page → back to /dashboard/#billing → plan starts without a reload (7f337bb) |
| 2 | Paid, but the tab or browser closed before the redirect | PASS | unlock kept in the browser; 'Already paid? Activate'; checkout restore by payment id |
| 3 | Payment pending (UPI collect, bank delay) | PASS | checkout handles pending; PinVeil applies only a server-verified unlock |
| 4 | Payment failed or cancelled | PASS | checkout says nothing was charged; billing off says so (503 billing_off) |
| 5 | Renewal succeeded | N/R | no auto-renewal: each payment buys 30/365 days |
| 6 | Renewal late (India: Dodo debits card and UPI renewals 48–51 h after the renewal date, docs read 17 Dec 2026) | N/R | no renewals |
| 7 | Renewal failed after grace | PASS | plan ends at plan_until, account reads Free, projects and keys stay (usage.mjs planId) |
| 8 | Last days of a timed plan | PASS | 'until <date>' in Billing, no countdown |
| 9 | Cancel | N/R | nothing to cancel: no renewal |
| 10 | Refund (inside the refund window in the Terms) | FIXED | refund ends the unlock in the checkout; admin 'plan by hand' now ends the PinVeil plan too (ebbc442) |
| 11 | Dispute or chargeback | PASS | checkUnlock refuses disputed/refunded payments at redeem time |
| 12 | Upgrade (week → month → lifetime) | PASS | a bigger plan replaces a smaller one at once; never downgrades (17dd36c) |
| 13 | New computer, browser or reinstall | PASS | plan lives on the account, any browser |
| 14 | Two browsers on one key | PASS | one payment, one account (409 unlock_used) |
| 15 | Offline | N/R | server product, needs the network anyway |
| 16 | Tampered or made-up key | PASS | forged unlocks refused (test 'forged signature') |
| 17 | Lost receipt or key | PASS | support email; never asks for card numbers |
| 18 | Price change | PASS | prices in catalog.json; old payments keep their period |
| 19 | Tax and invoice (India: GST) | PASS | checkout's receipts; Razorpay India, PayPal abroad, Dodo EU/UK |

## Owner admin page (12)
Source: `00-hq/standards/admin-page-12-2026-12-23.md`. All FIXED in ebbc442 + 039587d (were missing).

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | A list of every customer | FIXED | GET admin/owners (all customers) |
| 2 | The day they joined | FIXED | joined date |
| 3 | The last time they signed in | FIXED | last seen (hourly, on sign-in and dashboard use) |
| 4 | Their plan | FIXED | plan + end date |
| 5 | A search bar that finds anyone | FIXED | search by name or id |
| 6 | A read-only "see what they see" view, written to the audit log before it opens | FIXED | read-only view, logged before it shows |
| 7 | Sign-in help | FIXED | sign-in help: one-time 30-minute link to add a passkey |
| 8 | Refund | FIXED | refund in Razorpay/PayPal, then plan by hand |
| 9 | Block / pause | FIXED | pause/unpause (dashboard + new sessions refused) |
| 10 | Every error and which customer hit it | FIXED | errors with the customer, 14 days |
| 11 | A feature off switch that needs no new deploy | FIXED | four switches, no deploy |
| 12 | A log of every admin action | FIXED | admin log written before each action |

## Pen test 20 (rows 124-143)
Source: `00-hq/standards/pentest-20-2026-12-18.md`: the same rows as ENG 124-143 above (all PASS, N/R or PLATFORM).

## Reel checklists 17 and 18 Dec
Source: `00-hq/audit/reel-checklists-2026-12-17.md`, `-18.md`.

| Normal-user break | Status |
|---|---|
| Double-tapped pay | checkout button locks; PinVeil buttons lock while busy |
| Capital-letter email | no email |
| Apostrophe in a name | "Asha's Café" tested |
| iPhone photo | no uploads (N/R) |
| Password reset mail | no passwords; sign-in help link instead (FIXED) |
| Another time zone | UTC stored, local shown |
| Lost signal after paying | re-redeem on tab focus + checkout restore |
| No delete button | in-product deletion (FIXED, b0bbfbe) |
| Hide-my-email | no email |
| 10,000 at once | limits + CAS; 40-at-once race test (FIXED for PinVeil, ff4b492) |

| SaaS hole | Status |
|---|---|
| CORS lockdown | PASS, browser routes + allowed origins only |
| Debug off | PASS |
| Bot check on public forms | PASS, passkey-bound sign-up + rate limits; sandbox per-IP limit |
| Private buckets | N/R, none |
| 15 mapped rows | see ENG 2, 5, 6, 7, 31, 32, 81, 82, 84, 90, 98, 100, 101, 102, 107 above |

17 design polish tips: section above. 18 Dec 20 attacks: ENG 124-143.

## 15 project docs
Source: `00-hq/PROJECT-DOCS.md`.

| Doc | Where for PinVeil |
|---|---|
| CONSTRAINTS | root + 08-microapps CLAUDE.md |
| ARCHITECTURE | spec/SERVER.md |
| DECISIONS | 00-hq/DECISIONS.md (22 Dec prices row) |
| FLOW | spec/API.md + spec/PRODUCT.md real-time table |
| CLAUDE/AGENTS | 08-microapps/CLAUDE.md |
| HANDOVER | this report + README |
| CHECKLIST | this audit |
| BUGS | security/PENTEST-2026-12-22.md + commits |
| ROADMAP | spec/PRODUCT.md + report 'what only Akhil can do' |
| ROLLBACK | 00-hq/launch/ROLLBACK.md 4b (new) |
| DEPENDENCIES | 00-hq/DEPENDENCIES.md PinVeil row (new) |
| DIFFS | git history on the branch |
| ENV.template | .env.example (new) |
| MODELS | no AI models used (N/R) |
| MENTAL-MODEL | spec/PRODUCT.md |

## Trading quant mistakes (20)
Not relevant: PinVeil does no trading.

