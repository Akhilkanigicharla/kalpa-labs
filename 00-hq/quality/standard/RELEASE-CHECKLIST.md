# Kalpa release checklist (built by `build_master.py`; do not edit by hand)

158 items need a person before a product goes live or ships an update. Copy the rows for your product's types
into its release note and mark each one done, not relevant (with why), or missing (with a task id).

## ops-reliability

- [ ] M001 Load Balancing (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M015 CDNs (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M017 Monitoring (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M019 Exponential Backoff (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M044 Cache Invalidation (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M048 Health Checks (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M050 Alerting (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M051 Distributed Tracing (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M052 Structured Logging (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M054 Uptime Monitoring (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M060 Semantic Versioning (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M061 API Versioning (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M063 Unit vs Integration vs End-to-End Tests (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M064 Load Testing (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M076 Mobile Responsiveness (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M102 Audit Logs (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M107 Penetration Testing (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M108 Multiple Servers / Redundancy (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M109 Auto Scaling (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M128 GraphQL aliases and batching (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)

## ux

- [ ] M007 Input Validation (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M009 Error Handling (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M020 Idempotency (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M022 Reverse Proxies (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M023 API Gateways (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M159 Optimistic UI updates (web-page, web-app, browser-extension, mobile-app)
- [ ] M160 Skeleton loaders (web-page, web-app, browser-extension, mobile-app)
- [ ] M161 Loading and empty states (web-page, web-app, browser-extension, mobile-app)
- [ ] M162 Autosave (web-page, web-app, browser-extension, mobile-app)
- [ ] M163 Debouncing (web-page, web-app, browser-extension, mobile-app)
- [ ] M164 Throttling (web-page, web-app, browser-extension, mobile-app)
- [ ] M165 Command palette (web-page, web-app, browser-extension, mobile-app)
- [ ] M166 Persistent navigation (web-page, web-app, browser-extension, mobile-app)
- [ ] M167 Keyboard shortcuts (web-page, web-app, browser-extension, mobile-app)
- [ ] M169 Reusable data table (web-page, web-app, browser-extension, mobile-app)
- [ ] M171 Bulk actions (web-page, web-app, browser-extension, mobile-app)
- [ ] M172 Smart form validation (web-page, web-app, browser-extension, mobile-app)
- [ ] M173 Onboarding data capture (web-page, web-app, browser-extension, mobile-app)
- [ ] M174 Tier-based UI indicators (web-page, web-app, browser-extension, mobile-app)
- [ ] M175 Referral and affiliate pages (web-page, web-app, browser-extension, mobile-app)
- [ ] M177 Destructive action protection (web-page, web-app, browser-extension, mobile-app)
- [ ] M178 Graceful error recovery (web-page, web-app, browser-extension, mobile-app)
- [ ] M296 Form: No thank-you (web-page, web-app, browser-extension, mobile-app)
- [ ] M303 Form: No reason to fill it in (web-page, web-app, browser-extension, mobile-app)
- [ ] M305 Form: No text back (web-page, web-app, browser-extension, mobile-app)
- [ ] M306 Form: Hidden below the fold (web-page, web-app, browser-extension, mobile-app)

## backend

- [ ] M008 HTTP Status Codes (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M035 Race Conditions (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M036 Connection Pooling (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M041 Webhooks (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M042 Background Jobs (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M045 Read Replicas (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M046 Horizontal vs Vertical Scaling (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M047 Stateless Services (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M049 Graceful Shutdown (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M057 Infrastructure as Code (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M059 Branching Strategies (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M069 Concurrency (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M070 Async / Await (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M073 Disaster Recovery (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M078 Technical Debt (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M084 SSRF (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M088 Mass Assignment (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M089 IDOR (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M090 Brute Force Protection (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M091 Account Lockout (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M093 Magic Links (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M094 Passkeys (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M095 Single Sign-On (SSO) (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M096 Role-Based Access Control (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M103 Encryption at Rest (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M105 Hashing vs Encryption (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M106 Salting (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M110 Sharding (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M129 2FA / one-time code replay (RFC 6238 §5.2) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M149 Sso (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M152 Cap theorem (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M153 Sql vs nosql (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M154 Db sharding (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M155 Db replication (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M156 Consistent hashing (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M157 Bloom filters (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M158 Distributed locking (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)

## privacy-data

- [ ] M011 Database Indexing (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M013 Backups (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M037 Database Normalization (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M038 Soft Deletes (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M039 Data Validation on the Server (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M074 Data Privacy (GDPR) (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M118 Delete Account and Data (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M151 Data privacy gdpr india dpdp act 2023 (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)

## fonts

- [ ] M014 Caching (web-page, web-app, browser-extension, mobile-app, serverless-function)

## docs

- [ ] M024 Docker (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M062 API Documentation (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M079 Reading Documentation (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)

## legal-launch

- [ ] M026 Message Queues (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M028 Session Management (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M053 Error Tracking (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M056 Staging Environments (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M058 Code Review (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M080 Reading Error Messages (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M122 Bot Check on Public Forms (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M123 Private Storage Buckets (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M200 Fewer alignment lines (web-page, web-app, browser-extension, mobile-app)
- [ ] M203 All shades the same hue (web-page, web-app, browser-extension, mobile-app)
- [ ] M274 Dated commits on GitHub as proof of creation (web-page, web-app, browser-extension, mobile-app, digital-product)
- [ ] M275 Trademark decision (owner's call) (web-page, web-app, browser-extension, mobile-app, digital-product)
- [ ] M290 Free tools and free models only; agents use the best free model per task (agent-system, chat-bot)
- [ ] M292 Every claim and number on a page has a source (web-page, web-app, browser-extension, mobile-app, digital-product)

## security

- [ ] M029 Two-Factor Authentication (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M031 XSS (Cross-Site Scripting) (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M040 File Upload Security (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M065 Debugging (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M072 Cost Monitoring (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M092 Password Reset Flows (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M099 Token Expiration and Refresh (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M101 Secret Rotation (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M124 HTTP/2 Rapid Reset (CVE-2023-44487) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M125 Long usernames vs bcrypt's 72 bytes (Okta, Nov 2024, "52-character username") (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M126 SAML signature bypass (ruby-saml CVE-2024-45409, CVE-2025-25291/25292) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M127 nOAuth email spoof (Descope, Jun 2023) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M130 ReDoS (catastrophic backtracking) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M131 JWT algorithm confusion (alg none, RS256→HS256) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M132 HTTP request smuggling (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M133 Web cache poisoning (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M134 Spoofed IP header (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M135 Views bypass RLS (Supabase linter 0010) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M136 Math.random tokens (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M138 Padding oracle (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M139 Prototype pollution (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M140 Server-side template injection (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M142 WebSocket hijacking (CWE-1385) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M144 Nothing Internal in a Deploy (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)

## performance

- [ ] M066 Profiling (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)

## motion

- [ ] M071 Memory Leaks (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M277 No animation on actions done 100+ times a day (web-page, web-app, browser-extension, mobile-app)
- [ ] M278 Ease-out for entering, ease-in for leaving; no linear UI motion (web-page, web-app, browser-extension, mobile-app)
- [ ] M279 UI motion 150-300 ms; nothing over 500 ms blocks the user (web-page, web-app, browser-extension, mobile-app)
- [ ] M281 Animations are interruptible (no locked UI while animating) (web-page, web-app, browser-extension, mobile-app)

## payments

- [ ] M117 Payment After Lost Signal (web-page, web-app, browser-extension, mobile-app, serverless-function)
- [ ] M137 Timing attack on secret comparison (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M141 XXE file read (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M145 Clone Test (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M146 Owner Admin Page (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M147 Feature Off Switch Without a Deploy (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system)
- [ ] M213 Urgency in words (web-page, web-app, browser-extension, mobile-app)
- [ ] M286 Built for the whole world: global prices/currencies, not India-only (web-page, web-app, browser-extension, mobile-app, digital-product)
- [ ] M287 Payments: Razorpay (India) + PayPal (abroad), live keys only in env (web-page, web-app, browser-extension, digital-product)

## seo

- [ ] M143 Unicode username takeover (Spotify, 2013) (serverless-function, chat-bot, agent-system, web-app, trading-bot, web-app)
- [ ] M192 Core Web Vitals (web-page, web-app)
- [ ] M195 Clean URL slugs (web-page, web-app)
- [ ] M197 Search Console (web-page, web-app)

## design

- [ ] M204 Buttons on one line (web-page, web-app, browser-extension, mobile-app)
- [ ] M205 Eased gradients (web-page, web-app, browser-extension, mobile-app)
- [ ] M207 Fade overlaps as a group (web-page, web-app, browser-extension, mobile-app)
- [ ] M208 Highlights stick out (web-page, web-app, browser-extension, mobile-app)
- [ ] M215 Tint shadows on colour (web-page, web-app, browser-extension, mobile-app)

## content-brand

- [ ] M289 Shown to the owner before going live or demoed (web-page, web-app, serverless-function, browser-extension, chat-bot, trading-bot, agent-system, digital-product, mobile-app)
