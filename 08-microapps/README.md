# b8 · Micro-apps (Seedling Grove) 🌱

Added by Akhil on 12 Nov 2026: "Add this as new earning model and work on it", after the Starter Story video
"How I Made $1M Building 30 Micro-Apps" (Sanskar Tiwari: 30+ small products in 6 years, 8 earn, over $1M total; first 2 years earned nothing).

## How this world works
1. **Pick from real revenue data, not guesses.** TrustMRR public AI endpoints only (`https://trustmrr.com/api/ai/discovery`, `/startup/{slug}.md`); its `llms.txt` says do not scrape the site. Every idea needs 2 sources (CLAUDE.md fact rule).
2. **One problem per app.** Small enough to build v1 in under 2 weeks with free tools (Netlify / Cloudflare free, Supabase free, free models).
3. **Users from where people already look:** app stores (Chrome Web Store, Google Workspace Marketplace, Play Store), Google search pages, one evergreen YouTube demo per app, Facebook groups, short videos.
4. **Proof before scale.** First signal = free sign-ups and real use. No payments until delivery is proven and Akhil says go (18 Oct rule). Keep apps that earn, retire the rest.
5. Same rules as every world: engineering checklist, 20 SaaS UX patterns, 20-item SEO list, DPDP privacy, show Akhil before anything goes live.

## Apps
| App | Problem (one) | Why (data, 12 Nov 2026) | Status |
|---|---|---|---|
| [Kalpa QR](qr/) | Dynamic QR codes that stop working when a trial ends | A dynamic-QR SaaS shows $7,524 MRR / 38,492 customers on TrustMRR; dynamic QR market ~$1.49B in 2026 (DIResearch); India is the fastest-growing QR market (Scanova); QR Code Generator Pro: 9,194 Trustpilot reviews averaging 1.5 stars over codes dying after 14 days (Pageloot, Trustpilot) | v1 built 8 Dec (static never-expiring codes: link, UPI, Wi-Fi, text, phone; tests green; not live). Dynamic codes = v1.1 |
| [Map Story](map-story/) | Animated map explainer videos made inside the Claude app (a skill), incl. Telugu/Hindi | Viral free kit: 1.5M views, 28K bookmarks (X, 7 Dec 2026); all popular free rivals need a PC + Claude Code (GitHub, 19 Dec); Claude Pro in India ₹2,000/mo, India = 2nd market (TechCrunch) | Built 19 Dec (skill + 19 tests + 3 demos); not listed; price/channel wait on Akhil |
| [Chart Story](chart-story/) | Animated chart videos (bar race, line, compare) made inside the Claude app (a skill), Indian number formats, Telugu/Hindi | Flourish keeps MP4 export on Enterprise (two third-party pages, 22 Dec); top bar-race repo 1,455 stars, no skill makes MP4 (GitHub, 22 Dec) | Built 22 Dec (skill + 19 tests + 3 examples); not listed; price waits on Akhil |

Research: [research/idea-scan-2026-11-12.md](research/idea-scan-2026-11-12.md).


## Standard
Every micro-app meets the Kalpa standard (153 checks: `00-hq/design/ENGINEERING-CHECKS.md` 113 + UX 20 + SEO 20) before it's ticked. When the first app's code lands, add it to `WORLDS` in `00-hq/tools/eng_check.py` and run `python3 00-hq/tools/eng_check.py <app> --md`.
