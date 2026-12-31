# Product audit and rebuild plan (23 Dec 2026)

Asked by Akhil, 23 Dec 2026: our products are basic HTML pages, not real applications people pay for; check the best GitHub repos, apply every Kalpa standard, build production grade on the best free open-source stack (Kubernetes not required, "choose best accordingly").

All figures were read on 23 Dec 2026 (some pages were served as stored copies; the copy date is in the research notes). One source unless marked. "estimate" = our reasoning, not a source.

## 1. Where we really stand
| Fact | Value | Source |
|---|---|---|
| Paid sales, all products, ever | 0 (one ₹199 test payment by Akhil, refunded) | Razorpay API, all payments |
| Tab Lifeboat users | 5, no ratings, v2.6.0, updated 18 Dec 2026 | Chrome Web Store listing |
| Telegram channels | Kalpa Labs 2 members, Telugu Deals 3 | 00-hq/status/scorecard.json |
| Site visits | not measured (Netlify read failed in scorecard; no analytics on purpose) | scorecard.json |

## 2. Product by product
| Product | What it is today | Market evidence | Verdict |
|---|---|---|---|
| Kalpa QR | Static never-expiring QR maker, not live | QR Code AI $13,883 MRR, 1,568 subs (TrustMRR, Stripe-verified); Bitly+Egoditor $75M ARR (TechCrunch 2021); top complaint: codes killed after trial (qr-code-generator.com Trustpilot 1.3 from 9,315) | **Rebuild into a real app** (dynamic codes that never die, analytics, bulk, API) |
| Tab Lifeboat | Local backup extension, live, 5 users | OneTab 2M users 3.8★, Session Buddy 1M 3.3★, Toby 300K ($54/yr), Workona 200K; #1 complaint: lost tabs | **Rebuild** (proven-safe backups, encrypted cloud copy in user's own Drive, crash recovery, more importers); price fits "$20 a year" pushback |
| SearchMyAIChats | Built in PR 143/216, own thread | see its thread | **Own thread** (cmsg_…UQ8WQ), not duplicated here |
| Photo Studio | Passport photo PWA prototype | PhotoAiD ~$10M revenue 2023 (Wikipedia); Smartphone ID 2.4M downloads 3.77★; id-photo.pro 2.9★ (hidden subscription); US State Dept free checker pilot from Dec 2026 | **Rebuild as one-time-price visa/ID photo app** for many countries, per-rule pass/fail, "rejected = refund" |
| Exam kits + tracker | Google Sheets ₹199 + web tracker | Testbook ₹797/yr for 1.5L mocks; tracker apps stay small (TrackyyIO 50K installs, sync is #1 complaint); Topmate SSC roadmap call ₹314 × 100 sessions | **Rebuild as a real study app** (daily plan that adapts, FSRS revision quizzes, sync, Telugu+English); kits become content inside it |
| BotBhai | WhatsApp bot + voice + leads + ads guard, no customers | Fresha 140K businesses, AI add-on $29.95/location; solo AI receptionists on TrustMRR: $49 MRR and $0; WhatsApp allows booking bots (not general AI chat) since 15 Jan 2026 | **Improve and narrow** to WhatsApp booking for salons on the official Cloud API, done-for-you |
| Calculators site | Free EN+TE calculators | ap7am 61 Telugu calculators free; lenders have Telugu pages | **Keep free** as the top of the funnel into paid apps |
| Telugu deals channel | 3 members | big channels 100K–950K; Amazon.in 0.5–1.75% | **Pause** (agents only, no build time) |
| Tax + SIP sheet | India sheet ₹199 | India tax calculators/templates free; budget sheets abroad sell (PrioriDigitalStudio 181,505 Etsy sales) | **Make free** lead magnet; a world budget planner later if wanted |
| Map Story / Chart Story | Claude skills ₹299–499 | Remotion's free official skills cover maps; Mult.dev app < $1K/mo (Adapty estimate); skill sellers mostly $0 | **Retire as paid**, give free |
| Ledger Peaks audit | ₹4,999 / $299 evidence pack | Vanta $400M ARR owns trust; BSI issued only 50 ISO 42001 certs; EU high-risk duties moved to Dec 2027 | **Retire the audit**; free cost dashboard on Langfuse/LiteLLM at most |
| Agent team template | ₹299 / $9 | crewAI 61K★, LangGraph 45K★ free; n8n forum: paid templates sell nothing | **Release free** |
| PinVeil | Shuffling PIN pad | Motorola/LineageOS have it free; ScrambleLock 50+ downloads; buyers are banks (long sale) | **Free open-source component** |

Retiring or pausing any product waits for Akhil's yes (CLAUDE.md rule 0).

## 3. Rebuild order (money potential × worldwide demand ÷ effort)
1. **Kalpa QR Pro**: proven MRR market, clear trust gap, small build on Cloudflare Workers + D1.
2. **Tab Lifeboat Pro**: existing store listing, big unhappy rival user base, small build.
3. **Photo Studio**: proven spend per user, browser-only processing, small server.
4. **Exam study app**: big demand, strong rivals; bigger build (Supabase accounts + sync).
5. **BotBhai for salons**: done-for-you service on Chatwoot (MIT outside enterprise/) + Cal.diy (MIT since 15 Apr 2026).

## 4. Production stack (chosen per product, not one size)
Oracle Always Free A1 is now 2 OCPU / 12 GB (halved ~15 Jun 2026; Oracle docs + InfoQ), Hyderabad has one availability domain, so one box = one point of failure. So customer entry points live on serverless, and the A1 runs only what needs a server.
| Need | Choice | Why |
|---|---|---|
| Redirects, licences, webhooks | Cloudflare Workers + D1 + R2 | 100K req/day, D1 100K writes/day, R2 free egress; stays up if Oracle is down |
| Accounts + sync (study app) | Supabase Auth + Postgres | 50K MAU free; GitHub Actions keep-alive + nightly pg_dump to R2 (Supabase free has no backups and pauses after 1 idle week) |
| Image work | In the browser (WASM, MediaPipe Apache-2.0) | no upload, no server RAM |
| Bot + long-running jobs | k3s on the A1, Traefik, Cloudflare Tunnel, Flux (GitOps, rollback = git revert), SOPS+age, CloudNativePG, Valkey (BSD; Redis 8 is AGPL) | rolling deploys, readiness probes, rollback |
| Watching | Prometheus + Grafana (unmodified AGPL, internal), Uptime Kuma on an E2 micro, GitHub Actions outside check | alerts don't depend on the box they watch |
| Backups | nightly to R2 + Oracle Object Storage; weekly restore test in Actions | a backup only counts once a restore passes |
| Payments | Razorpay (India) + PayPal (abroad) via a Worker webhook that issues signed licence keys | ExtensionPay is Stripe-only, no Razorpay/PayPal |
Not used: MinIO (community edition stopped 2025), Keycloak (~1.25 GB per pod), PocketBase (pre-1.0, left GitHub Nov 2026).

## 5. Company brain
The brain gets for each product: a runbook (00-hq/brain/runbooks/<product>.md), health checks it can read, and deploy/rollback as GitHub workflows it can start only through PRs. "Keep my tap" stays: the brain never starts the coder or merges without Akhil's yes.

## 6. Open checks
PAYG keeping 4 OCPU/24 GB and reclaim exemption (unverified); Cloudflare Tunnel pricing 2026 (2021 source); Flux vs Argo RAM (one blog); Reddit not searchable from our tools.
