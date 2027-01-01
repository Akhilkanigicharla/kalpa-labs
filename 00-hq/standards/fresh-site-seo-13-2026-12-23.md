# Kalpa standard: fresh-site SEO process (from Akhil's reel, 23 Dec 2026)

Source: Ghulamalishorts Facebook reel "Fresh Website SEO Process" (sent 23 Dec 2026, 18:59 IST), read frame by frame
signed out. The reel's full list is behind a "comment checklist" gate; these are the 13 steps it showed on screen.
All of it now lives in `00-hq/design/SEO-CHECKS.md` (rows 1-25) and runs in `00-hq/site/tests/test_seo.py` for every
public Kalpa site; this file maps the reel to those rows.

| Reel step | Kalpa row | Status 23 Dec 2026 |
|---|---|---|
| Submit your sitemap in GSC | SEO 1 + 19 | sitemap auto-checked; Search Console waits on Akhil's laptop (CEO queue C66) |
| Request indexing for your homepage | SEO 19 (manual) | same step as C66, done right after verifying |
| Add Bing Webmaster Tools | SEO manual row + IndexNow | IndexNow key + `00-hq/tools/indexnow.py` already send pages to Bing; Webmaster Tools import after C66 |
| Install Google Analytics | A270 (PostHog, cookieless) | Kalpa uses cookieless analytics with a privacy line, not Google Analytics (DPDP, cookie consent) |
| Create a Google Business Profile | not for Kalpa Labs | it is for a place customers visit; Akhil's rule: never show his address. BotBhai customers get it (local-seo-checklist) |
| Switch to HTTPS | SEO 16 | auto |
| Test the website on your phone | SEO 15 + rule 5 tap test | auto (390 px tap sweep) |
| Unique page titles | SEO 22 (new) | auto; found the BotBhai page copying the home title and description (fixed) |
| Add a favicon | SEO 21 | auto |
| Add the brand name of the site | SEO 23 (new) | auto: og:site_name on every public page + WebSite schema name on home (21 pages were missing it, fixed) |
| Redirect all the old URLs | SEO 25 (new) | auto: every internal redirect lands on a real page |
| Check the page speed | SEO 14 | half auto (page weight); PageSpeed numbers once live |
| Allow AI search bots | SEO 24 (new) | auto: robots.txt may never shut out Google, Bing, OAI-SearchBot, PerplexityBot, Claude-SearchBot etc. |

Sources checked 23 Dec 2026: Google Search Central "Site names" (WebSite structured data + og:site_name) and "Redirects";
OpenAI "Overview of OpenAI crawlers" (OAI-SearchBot vs GPTBot); Anthropic crawler help page (ClaudeBot, Claude-User,
Claude-SearchBot); indexnow.org documentation (Bing; Google does not use IndexNow).
