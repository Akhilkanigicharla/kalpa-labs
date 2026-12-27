# Kalpa master standard (built by `00-hq/quality/standard/build_master.py`; do not edit by hand)

312 items, every one applies to every product of its type, every time (Akhil, 22 Dec 2026).
Checked by a tool: 154. Checked by a person at release (see RELEASE-CHECKLIST in the product): 158.

| Category | Items |
|---|---|
| backend | 47 |
| ux | 40 |
| security | 39 |
| ops-reliability | 31 |
| seo | 29 |
| legal-launch | 27 |
| trading | 20 |
| docs | 18 |
| privacy-data | 17 |
| payments | 12 |
| motion | 9 |
| design | 8 |
| accessibility | 6 |
| fonts | 4 |
| content-brand | 4 |
| performance | 1 |

## backend

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M008 | HTTP Status Codes | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-008, PRA-060 |
| M035 | Race Conditions | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-035, PRA-052 |
| M036 | Connection Pooling | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-036, PRA-050 |
| M041 | Webhooks | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-041, PRA-061 |
| M042 | Background Jobs | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-042, PRA-062 |
| M043 | Cron Jobs | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check CI-TIMEOUT | ENG-043, PRA-063 |
| M045 | Read Replicas | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-045, PRA-051 |
| M046 | Horizontal vs Vertical Scaling | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-046, PRA-096 |
| M047 | Stateless Services | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-047, PRA-097 |
| M049 | Graceful Shutdown | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-049, PRA-066 |
| M055 | Feature Flags | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check ENV-EXAMPLE | ENG-055, PRA-089 |
| M057 | Infrastructure as Code | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-057, PRA-091 |
| M059 | Branching Strategies | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-059, PRA-085 |
| M067 | Time Zones | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check NAIVE-DATETIME | ENG-067, PRA-053 |
| M068 | Character Encoding | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check TEXT-ENCODING | ENG-068, PRA-054 |
| M069 | Concurrency | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-069, PRA-067 |
| M070 | Async / Await | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-070, PRA-068 |
| M073 | Disaster Recovery | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-073, PRA-047 |
| M078 | Technical Debt | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-078, PRA-093 |
| M084 | SSRF | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-084, PRA-014 |
| M086 | Path Traversal | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check PATH-TRAVERSAL | ENG-086, PRA-016 |
| M088 | Mass Assignment | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-088, PRA-018 |
| M089 | IDOR | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-089, PRA-038 |
| M090 | Brute Force Protection | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-090, PRA-030 |
| M091 | Account Lockout | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-091, PRA-031 |
| M093 | Magic Links | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-093, PRA-033 |
| M094 | Passkeys | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-094, PRA-034 |
| M095 | Single Sign-On (SSO) | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-095 |
| M096 | Role-Based Access Control | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-096, PRA-036 |
| M098 | API Keys | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check LOG-SECRET | ENG-098, PRA-040 |
| M103 | Encryption at Rest | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-103, PRA-022 |
| M104 | Encryption in Transit | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Encryption in Transit (no http:// links); eng_check PLAIN-HTTP; eng_check TLS-O | ENG-104, PRA-021 |
| M105 | Hashing vs Encryption | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-105, PRA-023 |
| M106 | Salting | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-106, PRA-024 |
| M110 | Sharding | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-110 |
| M114 | Email Normalisation | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Email Normalisation (trim + lowercase before storing or looking up) | ENG-114 |
| M115 | Real Names | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Real Names (apostrophes, accents, Indian scripts pass) | ENG-115 |
| M119 | Relay and Alias Emails | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Relay and Alias Emails (Hide My Email, plus-addresses, long domains pass) | ENG-119 |
| M129 | 2FA / one-time code replay (RFC 6238 §5.2) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-129 |
| M149 | Sso | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-035 |
| M152 | Cap theorem | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-108 |
| M153 | Sql vs nosql | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-109 |
| M154 | Db sharding | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-110 |
| M155 | Db replication | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-111 |
| M156 | Consistent hashing | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-112 |
| M157 | Bloom filters | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-113 |
| M158 | Distributed locking | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-114 |

## ux

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M007 | Input Validation | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-007, PRA-005 |
| M009 | Error Handling | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-009, PRA-059 |
| M020 | Idempotency | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-020, PRA-057 |
| M022 | Reverse Proxies | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-022, PRA-101 |
| M023 | API Gateways | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-023, PRA-102 |
| M159 | Optimistic UI updates | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-01 |
| M160 | Skeleton loaders | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-02 |
| M161 | Loading and empty states | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-05 |
| M162 | Autosave | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-06 |
| M163 | Debouncing | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-07 |
| M164 | Throttling | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-08 |
| M165 | Command palette | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-03 |
| M166 | Persistent navigation | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-04 |
| M167 | Keyboard shortcuts | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-13 |
| M168 | Mobile-optimised layout | web-page, web-app, browser-extension, mobile-app | auto: test_form_ux.py / test_tap_sweep.py / site 404 check | UX-18 |
| M169 | Reusable data table | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-11 |
| M170 | Advanced filtering | web-page, web-app, browser-extension, mobile-app | auto: test_form_ux.py / test_tap_sweep.py / site 404 check | UX-12 |
| M171 | Bulk actions | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-10 |
| M172 | Smart form validation | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-09 |
| M173 | Onboarding data capture | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-15 |
| M174 | Tier-based UI indicators | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-14 |
| M175 | Referral and affiliate pages | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-16 |
| M176 | Custom 404 page | web-page, web-app, browser-extension, mobile-app | auto: test_form_ux.py / test_tap_sweep.py / site 404 check | UX-17 |
| M177 | Destructive action protection | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-19 |
| M178 | Graceful error recovery | web-page, web-app, browser-extension, mobile-app | manual: world design/ux-check.md row | UX-20 |
| M298 | Form: Too many fields | web-page, web-app, browser-extension, mobile-app | auto: form_check | FRM-01 |
| M299 | Form: Phone number required | web-page, web-app, browser-extension, mobile-app | auto: form_check | FRM-02 |
| M300 | Form: No thank-you | web-page, web-app, browser-extension, mobile-app | manual: manual + the form's own test | FRM-03 |
| M301 | Form: No instant follow-up | web-page, web-app, browser-extension, mobile-app | auto: submission-created.mjs + its test | FRM-04 |
| M302 | Form: Spam filter eating real people | web-page, web-app, browser-extension, mobile-app | auto: form_check + the form's own test | FRM-05 |
| M303 | Form: Captcha nobody can solve | web-page, web-app, browser-extension, mobile-app | auto: form_check | FRM-06 |
| M304 | Form: Tiny fields on mobile | web-page, web-app, browser-extension, mobile-app | auto: test_tap_sweep.py, ui_audit.py | FRM-07 |
| M305 | Form: Errors that erase what they typed | web-page, web-app, browser-extension, mobile-app | auto: form_check + the form's own test | FRM-08 |
| M306 | Form: A button that just says Submit | web-page, web-app, browser-extension, mobile-app | auto: form_check | FRM-09 |
| M307 | Form: No reason to fill it in | web-page, web-app, browser-extension, mobile-app | manual: manual | FRM-10 |
| M308 | Form: An inbox nobody checks | web-page, web-app, browser-extension, mobile-app | auto: form_check register | FRM-11 |
| M309 | Form: No text back | web-page, web-app, browser-extension, mobile-app | manual: manual | FRM-12 |
| M310 | Form: Hidden below the fold | web-page, web-app, browser-extension, mobile-app | manual: manual | FRM-13 |
| M311 | Form: No privacy note | web-page, web-app, browser-extension, mobile-app | auto: form_check, launch20.py row 6 | FRM-14 |
| M312 | Form: Nobody has tested it since launch | web-page, web-app, browser-extension, mobile-app | auto: form_check register | FRM-15 |

## security

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M004 | Secrets Management | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Secrets Management (no keys in browser code); eng_check: Secrets Management (no | ENG-004, PRA-003 |
| M005 | Authentication | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: eng_check: Authentication: login safety (tokens, JWT, roles, OTP, default passwords, accou | ENG-005, PRA-026 |
| M006 | Authorization | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: CI jobcard | ENG-006, PRA-027 |
| M027 | HTTPS / TLS | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check HDR-HSTS; eng_check PLAIN-HTTP; eng_check TLS-OFF | ENG-027, PRA-020 |
| M029 | Two-Factor Authentication | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-029, PRA-029 |
| M030 | SQL Injection | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: eng_check SQL-STRING | ENG-030, PRA-007 |
| M031 | XSS (Cross-Site Scripting) | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-031 |
| M032 | CSRF | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check COOKIE-FLAGS | ENG-032, PRA-009 |
| M040 | File Upload Security | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-040, PRA-019 |
| M065 | Debugging | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-065, PRA-078 |
| M072 | Cost Monitoring | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-072, PRA-077 |
| M081 | Content Security Policy | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check: Content Security Policy; eng_check HDR-CSP | ENG-081, PRA-011 |
| M082 | Security Headers | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check: Security Headers: Permissions-Policy; eng_check: Security Headers: Referrer-Pol | ENG-082, PRA-012 |
| M083 | Clickjacking | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check: Clickjacking; eng_check HDR-FRAME | ENG-083, PRA-013 |
| M087 | Command Injection | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check CMD-INJECTION | ENG-087, PRA-017 |
| M092 | Password Reset Flows | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-092, PRA-032 |
| M097 | Row-Level Security | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check DEFINER-SEARCH-PATH; eng_check RLS-MISSING; eng_check VIEW-DEFINER | ENG-097, PRA-037 |
| M099 | Token Expiration and Refresh | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-099, PRA-041 |
| M100 | Cookie Flags (HttpOnly, Secure, SameSite) | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check COOKIE-FLAGS; eng_check COOKIE-JS | ENG-100, PRA-042 |
| M101 | Secret Rotation | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-101, PRA-004 |
| M120 | CORS Lockdown | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: eng_check: CORS Lockdown (no wildcard origin on routes that read a login) | ENG-120 |
| M121 | Debug Mode Off in Production | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Debug Mode Off in Production | ENG-121 |
| M124 | HTTP/2 Rapid Reset (CVE-2023-44487) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-124 |
| M125 | Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-125 |
| M126 | SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-126 |
| M127 | nOAuth email spoof (Descope, Jun 2023) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-127 |
| M130 | ReDoS (catastrophic backtracking) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-130 |
| M131 | JWT algorithm confusion (alg none, RS256→HS256) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-131 |
| M132 | HTTP request smuggling | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-132 |
| M133 | Web cache poisoning | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-133 |
| M134 | Spoofed IP header | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-134 |
| M135 | Views bypass RLS (Supabase linter 0010) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-135 |
| M136 | Math.random tokens | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-136 |
| M138 | Padding oracle | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-138 |
| M139 | Prototype pollution | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-139 |
| M140 | Server-side template injection | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-140 |
| M142 | WebSocket hijacking (CWE-1385) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-142 |
| M144 | Nothing Internal in a Deploy | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-144 |
| M148 | Xss | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check CODE-EVAL; eng_check XSS-HTML-SINK; CI design | PRA-008 |

## ops-reliability

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M001 | Load Balancing | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-001, PRA-095 |
| M002 | Rate Limiting | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Rate Limiting: 00-hq/site/netlify/functions/app-dodo-checkout.mjs; eng_check: R | ENG-002, PRA-001 |
| M015 | CDNs | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-015, PRA-099 |
| M016 | Logging | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check LOG-SECRET | ENG-016, PRA-070 |
| M017 | Monitoring | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-017, PRA-072 |
| M018 | Timeouts | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Timeouts (every HTTP call has timeout=); eng_check: Timeouts (every server fetc | ENG-018, PRA-055 |
| M019 | Exponential Backoff | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-019, PRA-056 |
| M021 | Circuit Breakers | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: CI botbhai | ENG-021, PRA-058 |
| M025 | CI/CD | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check CI-ECHO-SECRET; eng_check CI-PR-TARGET; eng_check CI-SCRIPT-INJECTION; eng_check | ENG-025, PRA-083 |
| M034 | Principle of Least Privilege | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check CI-PERMISSIONS | ENG-034, PRA-039 |
| M044 | Cache Invalidation | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-044, PRA-100 |
| M048 | Health Checks | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-048, PRA-065 |
| M050 | Alerting | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-050, PRA-073 |
| M051 | Distributed Tracing | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-051, PRA-074 |
| M052 | Structured Logging | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-052, PRA-071 |
| M054 | Uptime Monitoring | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-054, PRA-076 |
| M060 | Semantic Versioning | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-060, PRA-086 |
| M061 | API Versioning | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-061, PRA-087 |
| M063 | Unit vs Integration vs End-to-End Tests | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-063 |
| M064 | Load Testing | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-064, PRA-103 |
| M076 | Mobile Responsiveness | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-076, PRA-107 |
| M077 | Performance Budgets | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: eng_check: Performance Budgets (page + JS < 250 KB); CI lighthouse.yml | ENG-077, PRA-104 |
| M102 | Audit Logs | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-102, PRA-043 |
| M107 | Penetration Testing | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-107, PRA-025 |
| M108 | Multiple Servers / Redundancy | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-108 |
| M109 | Auto Scaling | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-109 |
| M112 | Failover | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: eng_check: Failover (AI calls fall back to another model or a fixed reply) | ENG-112 |
| M128 | GraphQL aliases and batching | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-128 |
| M150 | Unit vs integration vs e2e tests | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: CI botbhai | PRA-082 |
| M292 | Tested like a real customer on a phone, 390 px light and dark | web-page, web-app, browser-extension, mobile-app | auto: ui-audit.yml; site-scorecard.yml | OWN-06 |
| M297 | Exam syllabus checked against the latest official notice + expert sources | digital-product | auto: kit-factcheck.yml | OWN-11 |

## seo

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M010 | Automated Testing | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check TESTS-MISSING; eng_check TESTS-NOT-IN-CI | ENG-010, PRA-081 |
| M085 | Open Redirects | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check OPEN-REDIRECT | ENG-085, PRA-015 |
| M143 | Unicode username takeover (Spotify, 2013) | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-143 |
| M179 | sitemap.xml | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-01 |
| M180 | robots.txt | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-02 |
| M181 | No stray noindex | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-03 |
| M182 | Canonical tag | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-04 |
| M183 | Meta title | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-05 |
| M184 | Meta description | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-06 |
| M185 | One H1 | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-07 |
| M186 | Heading order | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-08 |
| M187 | Alt text | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-09 |
| M188 | Schema markup | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-10 |
| M189 | Internal links | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-11 |
| M190 | No broken links | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-12 |
| M191 | Compressed images | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-13 |
| M192 | Core Web Vitals | web-page, web-app | manual: manual (Search Console etc.) | SEO-14 |
| M193 | Mobile layout | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-15 |
| M194 | HTTPS everywhere | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-16 |
| M195 | Clean URL slugs | web-page, web-app | manual: manual (Search Console etc.) | SEO-17 |
| M196 | og:image | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-18 |
| M197 | Search Console | web-page, web-app | manual: manual (Search Console etc.) | SEO-19 |
| M198 | llms.txt | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-20 |
| M199 | Favicon | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-21 |
| M200 | Unique titles and descriptions | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-22 |
| M201 | Site (brand) name | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-23 |
| M202 | Search and AI-search crawlers allowed | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-24 |
| M203 | Old URLs redirect | web-page, web-app | auto: 00-hq/site/tests/test_seo.py; lighthouse seo | SEO-25 |
| M205 | Meta tags + preview image | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs WARN `preview-image` + `test_seo.py` (SEO-CHECKS 4-6) | POL-02 |

## legal-launch

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M026 | Message Queues | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-026, PRA-064 |
| M028 | Session Management | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-028, PRA-028 |
| M033 | Dependency Vulnerabilities | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check DEPS-BOT | ENG-033, PRA-010 |
| M053 | Error Tracking | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-053, PRA-075 |
| M056 | Staging Environments | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-056, PRA-090 |
| M058 | Code Review | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-058, PRA-084 |
| M080 | Reading Error Messages | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-080, PRA-080 |
| M111 | Pagination + Limits | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check: Pagination + Limits (every list read has limit= or pages); eng_check: Paginatio | ENG-111 |
| M113 | Graceful Degradation | web-page, web-app, browser-extension, mobile-app, serverless-function | auto: eng_check: Graceful Degradation (browser fetch failures are caught) | ENG-113 |
| M116 | Phone Photo Uploads | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check: Phone Photo Uploads (iPhone HEIC accepted: accept="image/*" or lists heic) | ENG-116 |
| M122 | Bot Check on Public Forms | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-122 |
| M123 | Private Storage Buckets | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-123 |
| M204 | Fewer alignment lines | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-01 |
| M207 | All shades the same hue | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-04 |
| M215 | Nothing scrolls sideways | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs FAIL `sideways` + tap sweep | POL-12 |
| M222 | Terms of service | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-02 |
| M229 | Remove dark patterns (CCPA India Guidelines for Prevention and Regulation of Dark Patterns | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-09 |
| M231 | No fake reviews (only real reviews; CCPA/BIS online review standard IS 19000:2022) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-11 |
| M232 | No unsupported claims (every claim/number has a source or is removed) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-12 |
| M236 | Business details (name, contact email, grievance officer contact per Consumer Protection ( | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-16 |
| M238 | Unsubscribe link in every marketing email/message | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-18 |
| M276 | Terms forbid copying and scraping | web-page, web-app, browser-extension, mobile-app, digital-product | auto: 00-hq/tools/launch20.py (copyright); grep terms page | ACL-12 |
| M277 | Copyright line in the footer of every customer page | web-page, web-app, browser-extension, mobile-app, digital-product | auto: 00-hq/tools/launch20.py (copyright); grep terms page | ACL-13 |
| M278 | Dated commits on GitHub as proof of creation | web-page, web-app, browser-extension, mobile-app, digital-product | manual: owner | ACL-14 |
| M279 | Trademark decision (owner's call) | web-page, web-app, browser-extension, mobile-app, digital-product | manual: owner | ACL-15 |
| M294 | Free tools and free models only; agents use the best free model per task | agent-system, chat-bot | manual: MODELS.md review | OWN-08 |
| M296 | Every claim and number on a page has a source | web-page, web-app, browser-extension, mobile-app, digital-product | manual: facts-audit.yml | OWN-10 |

## trading

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M256 | Overfitting | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-01 |
| M257 | Revenge trading | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-02 |
| M258 | Look-ahead bias | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-03 |
| M259 | FOMO entries | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-04 |
| M260 | Averaging down | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-05 |
| M261 | Over-leverage | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-06 |
| M262 | Gambler's fallacy | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-07 |
| M263 | Ignoring costs | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-08 |
| M264 | Survivorship bias | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-09 |
| M265 | No stop-loss | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-10 |
| M266 | Small samples | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-11 |
| M267 | Confirmation bias | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-12 |
| M268 | Recency bias | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-13 |
| M269 | Anchoring | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-14 |
| M270 | Sunk cost | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-15 |
| M271 | Correlation is not causation | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-16 |
| M272 | Regime blindness | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-17 |
| M273 | Data snooping | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-18 |
| M274 | All-in on one | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-19 |
| M275 | Ignoring tail risk | trading-bot | auto: 07-trading/tests/test_metrics_reel_checklist.py; 07-trading/tests/test_a247_gate_checklist | QNT-20 |

## docs

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M024 | Docker | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-024, PRA-092 |
| M062 | API Documentation | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-062, PRA-088 |
| M079 | Reading Documentation | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-079, PRA-094 |
| M241 | Project doc: CONSTRAINTS.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-01 |
| M242 | Project doc: ARCHITECTURE.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-02 |
| M243 | Project doc: DECISIONS.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-03 |
| M244 | Project doc: FLOW.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-04 |
| M245 | Project doc: CLAUDE.md / AGENTS.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-05 |
| M246 | Project doc: HANDOVER.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-06 |
| M247 | Project doc: CHECKLIST.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-07 |
| M248 | Project doc: BUGS.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-08 |
| M249 | Project doc: ROADMAP.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-09 |
| M250 | Project doc: ROLLBACK.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-10 |
| M251 | Project doc: DEPENDENCIES.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-11 |
| M252 | Project doc: DIFFS.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-12 |
| M253 | Project doc: ENV.template.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-13 |
| M254 | Project doc: MODELS.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-14 |
| M255 | Project doc: MENTAL-MODEL.md | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: 00-hq/tools/test_project_docs.py | DOC-15 |

## privacy-data

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M011 | Database Indexing | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-011, PRA-044 |
| M012 | Database Migrations | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | auto: CI botbhai | ENG-012, PRA-045 |
| M013 | Backups | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-013, PRA-046 |
| M037 | Database Normalization | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-037, PRA-048 |
| M038 | Soft Deletes | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-038, PRA-049 |
| M039 | Data Validation on the Server | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-039, PRA-006 |
| M074 | Data Privacy (GDPR) | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-074 |
| M118 | Delete Account and Data | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-118 |
| M151 | Data privacy gdpr india dpdp act 2023 | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review | PRA-105 |
| M221 | Privacy policy | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-01 |
| M224 | Cookie policy | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-04 |
| M225 | Cookie consent banner (only if non-essential cookies/analytics are used; otherwise state " | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-05 |
| M226 | Check form consents (no pre-ticked boxes; consent text next to every form that collects da | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-06 |
| M227 | Collect only needed data (DPDP Act 2023 data minimisation) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-07 |
| M228 | Audit third-party SDKs/scripts (list each, what data it gets, remove unused) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-08 |
| M237 | Age consent for kids (DPDP: verifiable parental consent for under-18 data; no tracking/tar | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-17 |
| M240 | Data deletion option (user can request deletion; documented process + response time) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-20 |

## payments

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M117 | Payment After Lost Signal | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-117 |
| M137 | Timing attack on secret comparison | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-137 |
| M141 | XXE file read | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-141 |
| M145 | Clone Test | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-145 |
| M146 | Owner Admin Page | serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app | manual: manual review (row text) | ENG-146 |
| M147 | Feature Off Switch Without a Deploy | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-147 |
| M210 | Slashed zeros in code | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs WARN `slashed-zero` | POL-07 |
| M217 | Urgency in words | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-14 |
| M223 | Refund policy | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-03 |
| M230 | No hidden fees (final price incl. GST/fees shown before pay) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-10 |
| M290 | Built for the whole world: global prices/currencies, not India-only | web-page, web-app, browser-extension, mobile-app, digital-product | manual: region.js / pricing review | OWN-04 |
| M291 | Payments: Razorpay (India) + PayPal (abroad), live keys only in env | web-page, web-app, browser-extension, digital-product | manual: PAYMENTS.md review | OWN-05 |

## motion

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M071 | Memory Leaks | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-071, PRA-069 |
| M206 | 24 fps or more | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs WARN `low-fps`, FAIL `layout-motion` | POL-03 |
| M280 | Tap/touch feedback wherever the page is touched | web-page, web-app, browser-extension, mobile-app | auto: scorecard tap_feedback; 00-hq/design/test_tap.py | MOT-01 |
| M281 | No animation on actions done 100+ times a day | web-page, web-app, browser-extension, mobile-app | manual: review-animations skill | MOT-02 |
| M282 | Ease-out for entering, ease-in for leaving; no linear UI motion | web-page, web-app, browser-extension, mobile-app | manual: review-animations skill | MOT-03 |
| M283 | UI motion 150-300 ms; nothing over 500 ms blocks the user | web-page, web-app, browser-extension, mobile-app | manual: review-animations skill | MOT-04 |
| M284 | Respect prefers-reduced-motion everywhere | web-page, web-app, browser-extension, mobile-app | auto: grep @media (prefers-reduced-motion) per CSS | MOT-05 |
| M285 | Animations are interruptible (no locked UI while animating) | web-page, web-app, browser-extension, mobile-app | manual: review-animations skill | MOT-06 |
| M286 | Animate only transform/opacity (no layout jank, CLS under 0.1) | web-page, web-app, browser-extension, mobile-app | auto: lighthouse cls | MOT-07 |

## design

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M208 | Buttons on one line | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-05 |
| M209 | Eased gradients | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-06 |
| M211 | Fade overlaps as a group | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-08 |
| M212 | Highlights stick out | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-09 |
| M216 | No thin small text | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs FAIL `thin-small-text` | POL-13 |
| M218 | Full screens in svh | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs FAIL `vh-not-svh` | POL-15 |
| M219 | Tint shadows on colour | web-page, web-app, browser-extension, mobile-app | manual: screenshot review 390 px light+dark | POL-16 |
| M220 | Hang the quote marks | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs WARN `hang-quotes` | POL-17 |

## accessibility

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M003 | Environment Variables | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: eng_check ENV-EXAMPLE; eng_check ENV-UNDOCUMENTED | ENG-003, PRA-002 |
| M075 | Accessibility | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | auto: CI design | ENG-075, PRA-106 |
| M214 | Keep the focus ring | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs FAIL `focus-ring` | POL-11 |
| M233 | Alt text on every meaningful image | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-13 |
| M234 | Colour contrast WCAG 2.2 AA (4.5:1 text, 3:1 large text/UI) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-14 |
| M235 | Keyboard navigation (tab order, visible focus, no traps, skip link) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-15 |

## fonts

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M014 | Caching | web-page, web-app, browser-extension, mobile-app, serverless-function | manual: manual review (row text) | ENG-014, PRA-098 |
| M213 | Use the design system | web-page, web-app, browser-extension, mobile-app | auto: 00-hq/design/polishcheck.mjs `vibecheck.mjs` + review | POL-10 |
| M239 | License stock images/fonts/icons (record source + licence for each asset) | web-page, web-app, browser-extension, mobile-app, digital-product, chat-bot | auto: 00-hq/tools/launch20.py | L20-19 |
| M295 | Kalpa design system: tokens.css, approved fonts and palette only | web-page, web-app, browser-extension, mobile-app | auto: vibecheck.test.mjs; scorecard font families | OWN-09 |

## content-brand

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M287 | Never show the owner's street address anywhere | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: scorecard owner_address_like; launch20.py row 16 | OWN-01 |
| M288 | Never show the code repository link publicly | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | auto: scorecard owner_repo_link; gate grep | OWN-02 |
| M289 | Client pages carry only what a client needs (no agents, models, build status) | web-page, web-app, browser-extension, mobile-app, digital-product | auto: scorecard internal_words | OWN-03 |
| M293 | Shown to the owner before going live or demoed | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app | manual: owner | OWN-07 |

## performance

| ID | Item | Applies to | Check | Sources |
|---|---|---|---|---|
| M066 | Profiling | web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system | manual: manual review (row text) | ENG-066, PRA-079 |
