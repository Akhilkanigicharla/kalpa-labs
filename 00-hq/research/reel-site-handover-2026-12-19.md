# Reel check: "10 things before you hand over the site" (19 Dec 2026)

Sent by Akhil at 00:04 IST on 19 Dec 2026 (Facebook reel 2715707855556156, page "Mindset Affiliates", public).
Opened logged out in the cloud browser and watched frame by frame over three loops; the caption gives the full list.

## What the reel shows

A website-handover checklist on a made-up roofing site. **No tools, repos, apps or AI models are named or shown.**

| # | Reel item | Seen on screen | Kalpa already has it? |
|---|---|---|---|
| 1 | Connect their domain | caption only | Yes for our site (kalpalabs.dpdns.org). Glow-up: "help put it on the owner's domain". |
| 2 | Force HTTPS | yes | Yes: SEO row 16 + HSTS header (`test_headers.py`). |
| 3 | Submit the sitemap to Google | yes | Sitemap auto-checked (row 1); Search Console is a manual row (19) on Akhil's laptop. |
| 4 | Set up analytics | yes | Deliberately **no**: our privacy notice says we use no tracking or analytics tools. Not changed. |
| 5 | Test every form | yes | Form UX tests exist (`test_form_ux.py`); the live kit-payment webhook/email fix is its own task (18 Dec). |
| 6 | Add a favicon | caption only | **Gap found:** 12 kits/notes pages and the Tab Lifeboat thank-you page had no icon link. Fixed here. |
| 7 | Add a link preview image | yes | Yes: SEO row 18 (og:image 1200×630, < 300 KB). |
| 8 | Compress every image | yes | Yes: SEO row 13 (< 200 KB, width/height set). |
| 9 | Send the login and a short walkthrough video | yes | Glow-up handover had no walkthrough. Added to the checklist. |
| 10 | Put a monthly care plan in front of them | yes | Not offered. Glow-up is one time (₹4,999). Idea only; needs Akhil's yes and price data. |

## What changed (this branch)

- `00-hq/site/tests/test_seo.py`: new row 21, every public page must declare `<link rel="icon">` and the local file must exist.
  Run on main before the fix it reports 12 kits pages; after the fix: 00-hq/site, the Tab Lifeboat site, the calculators
  site, Ledger Peaks and the glow-up demo all pass.
- `03-kits/shop/build_shop.py` (+ notes/books builds): the shop ships its own copy of the site's icon trio
  (favicon.ico, favicon.svg, apple-touch-icon.png, same as the home page) and links it relatively, so it stays same-origin
  under the pages' strict CSP wherever the shop is served. Rebuilt dist and copied to `00-hq/site/kits/`; `test_shop.py`'s
  byte-for-byte check now covers the icons too.
- `00-hq/site/tab-lifeboat/thanks/index.html`: same three icon links.
- `00-hq/design/SEO-CHECKS.md`: row 21 Favicon.
- `01-botbhai/docs/ADDONS.md`: glow-up handover checks (domain + HTTPS on a phone, icon, WhatsApp preview, test every
  contact button, owner's own Search Console, no analytics by default, handover note + short screen recording) and the
  care plan noted as not offered.

## Sources (checked 18 Dec 2026, UTC)

1. Google Search Central, "Define a favicon to show in search results": add `<link rel="icon">` on the home page;
   one favicon per hostname; square, larger than 48×48 recommended.
   https://developers.google.com/search/docs/appearance/favicon-in-search
2. Evil Martians, "How to Favicon in 2026" (21 Jan 2026): the `favicon.ico` 32×32 + `icon.svg` + `apple-touch-icon.png`
   180×180 set. https://evilmartians.com/chronicles/how-to-favicon-in-2021-six-files-that-fit-most-needs
3. Our own home page `00-hq/site/index.html` already uses that exact trio, and the files are in `00-hq/site/`.

Not deployed. Netlify deploys are nearly used up this month; this goes out with the next batched deploy after merge.
