# Kalpa world scorecard, 17 Dec 2026 (worst first)

Akhil, 17 Dec 2026: "you made shitty job in all the worlds including deals ... do everything in detail burn less tokens".
Scored on what a customer or reader actually gets, plus the Kalpa standard (180 checks). Sources: live pages opened in a
390-500 px browser on 17 Dec 2026 ~13:30 UTC (t.me/s/Telugudeals2027, t.me/s/kalpalabs, kalpalabs.dpdns.org),
`eng_check.py <world>`, `polishcheck.mjs`, the marketing queue (`00-hq/marketing/autopilot/queue/`), the deals bot state,
`products.json`, `03-kits/shop/shop.json`, and the account's Claude routine list (run status, model, schedule).

P = pass, F = fail, ~ = partly. "Code" = eng_check FAIL rows (0 = pass). "Live" = what a stranger sees today.

| # | World | Code | Polish | Live today | Sells today | Reach | Worst gap | Fixed now |
|---|---|---|---|---|---|---|---|---|
| 1 | Marketing team | – | – | F: Kalpa Labs channel has 0 posts, 2 members | – | F | 6 cards since 14 Dec, 0 tapped; 2 of them were the model refusing ("CTA URL is missing"); tips were flat translations with filler lines | PR 77: refusal guard, hook + 3 steps rule, spoken-Telugu brief, placeholder links removed, 18/19 Dec rewritten |
| 2 | b5 Telugu Deals | P (404 row passes after build) | P | F: 3 members, 2 views a post; 2 test posts "VERIFY-CL-…" visible; 200-character links in the text | ~ Cuelinks links live | F | posts were store home/search pages that said "we did not check item prices"; growth plan put daily posting on Akhil | PR 77: link becomes a tap button with a store preview, shorter note, sale pages and coupons rank above home/search pages, plan rewritten (agents do it) |
| 3 | Token use (Claude routines) | – | – | F: 2 routines failed "usage limit reached" on 17 Dec | – | – | Build sprint (Opus) every 2 h = 12 runs/day; robot rooms refresh (Opus) every 2 h for a script-only job; a second morning brief duplicates the app's | live-rooms.yml (free GitHub runner) replaces the rooms routine once 2 Cloudflare secrets exist; routine changes need Akhil's yes in the main chat |
| 4 | Product promotion gate | – | – | F: every product is "unchecked" in products.json | – | – | no product can ever be promoted until the production-grade check writes a grade | next: run the check per product (separate task already open) |
| 5 | b3 Exam kits | P | P | ~ tracker live | F: shop.json checkout false | ~ | no paid sale possible; Kalpa Kits brand file still lists Tax & SIP at Rs 299 (approved price is ₹199) | noted; price line fix with the kits PR 71 |
| 6 | b6 Ledger Peaks / consulting | P (after build.py) | P | not deployed | F | F | no public page live | – |
| 7 | b4 Tab Lifeboat | P (4 header WARN: GitHub Pages can't send headers) | P | store listing live, 0 ratings | F: Pro not on sale (payment provider not chosen) | F | – | – |
| 8 | HQ site | P (1 WARN) | P | P: home loads, chat, pilot form | ~ BotBhai pilot sign-ups only | ~ | "7 products" tree still shows Trading Lab (Akhil's own trading, not a client product) and a "Powered by Netlify" badge | next deploy |
| 9 | b1 BotBhai | P (6 WARN, platform-signed webhooks) | P | pilot form on site | ~ free pilot | ~ | – | – |
| 10 | b2 apps, b8 QR | P | P | not live | F | F | waiting on Akhil's go per app | – |
| – | b7 Trading | P | – | demo only, untouched | never sold (SEBI) | never promoted | – | – |

## What "fixed" means here
Code is on branch `quality/marketing-deals-2026-12-17` (PR 77) with tests green locally (autopilot 44, marketing,
pipeline, deals bot 5 suites, d1_push 4). Nothing above is deployed or posted; public posts still wait for Akhil's tap.
