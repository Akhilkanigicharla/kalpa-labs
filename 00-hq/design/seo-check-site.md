# SEO check: Kalpa Labs site (kalpalabs.dpdns.org) incl. /kits/ (11 Dec 2026)

Automated: `python3 00-hq/site/tests/test_seo.py` **PASS** (16 of 20 checks) on 11 Dec, after the fix below.

**Fixed 11 Dec (check 6, "never claims more than is built"):** the meta description, the Organization JSON-LD description,
`llms.txt` and the "Customer messages" step (English + Telugu) said BotBhai answers on WhatsApp. WhatsApp is not live yet
(website chat + Telegram today), so search snippets and AI answers would have promised it. Now: "website chat and Telegram today,
WhatsApp next". **Still saying WhatsApp, left for the website task:** the pricing lines (f2 "WhatsApp bot…", Starter
"WhatsApp chat link + QR poster", Lite "WhatsApp bot") in `index.html` and `app.js`; the form's "WhatsApp number" + consent
lines are fine (Akhil replies from his own WhatsApp). Goes live with the next site deploy (laptop zip must be rebuilt).

**22 Dec 2026, home page for the whole world:** title, meta description, OG text, Organization JSON-LD (no `areaServed: IN`)
and `llms.txt` now describe Kalpa Labs as small, focused tools for people and small businesses everywhere, with each
product's real state (Tab Lifeboat free on Chrome; Map Story on sale in India, paying from outside India opens soon; exam kits
and BotBhai for India; Photo Studio, Kalpa QR, Telugu Deals and Ledger Peaks coming soon). `test_seo.py` PASS. Still open:
`og.png` shows the old BotBhai line ("replies in Telugu, Hindi or English"), so its alt text was kept true to the picture; a new
worldwide card image is a follow-up.

| # | Manual check | Status |
|---|---|---|
| 14 | Core Web Vitals | `lighthouse.yml` asserts LCP ≤ 2.5 s, TBT ≤ 200 ms; A126 Lighthouse SEO 100 on all 8 pages (8 Dec). Real PageSpeed mobile number: after the next deploy. |
| 17 | Clean URL slugs | `/`, `/privacy`, `/kits/`, `/kits/tgpsc-group2/` … lowercase, hyphens, no `.html`. |
| 19 | Search Console | **Missing: C66** (Akhil, laptop, 10 min). Without it there is no real query data for the content plan. |
| — | Target words | "salon booking chatbot Hyderabad", "Telugu chatbot for business", "TGPSC Group 2 study plan", "TG TET 2027 preparation" (`00-hq/marketing/CONTENT-PLAN.md`). |
