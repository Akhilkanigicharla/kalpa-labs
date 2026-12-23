# Affiliate links by code: which provider, and how it runs (12 Dec 2026)

Akhil, 12 Dec 2026: "Do I need to do that every time? Try to automate that too, assign an agent."

## Options checked (12 Dec 2026)

| Provider | Links by code? | Evidence | Verdict |
|---|---|---|---|
| **Cuelinks** | **Yes.** `POST https://developers.cuelinks.com/pub_api/v3/links/convert`, header `Authorization: Token <key>`; returns `tracking_url`, optional `short_url`, and `affiliated` (true = earns). Flipkart is a Cuelinks campaign. | Own API docs (developers.cuelinks.com, read 12 Dec); older v1 token API shown on Stack Overflow (question 36398749); sign-up free, minimum payout ₹500 to an Indian bank, Cuelinks keeps an unpublished share of commission (lilachbullock.com, Oct 2026, 1 source) | **Use this.** One-time setup by Akhil, then fully automatic |
| EarnKaro | No public API found; "Make Links" and the Magic Tool are inside the signed-in app/site | earnkaro.com profitshala "What is Magic Tool" (no API or key mentioned); EarnKaro blog: Make Links → paste → Make Profit Link | Keep only as the manual fallback (Akhil's app) |
| Flipkart Affiliate (direct) | Yes for members: API with `Fk-Affiliate-Id` + `Fk-Affiliate-Token`; returned URLs carry the tracking id | affiliate.flipkart.com/api-docs (registration page) | **New sign-ups paused** (cuelinks.com blog 26 May 2026, biased; haulpack.com 5 Sep 2026: "Flipkart has discontinued public affiliate sign-ups"). Not usable now |
| Amazon Associates India | Links must use Amazon's own "tagged" formats; separate sign-up | affiliate-program.amazon.in operating agreement (updated Nov 2021) | Later: `05-deals/PLAN.md` keeps Amazon until the channel has ~300 members |

Unverified: Cuelinks' exact commission share and whether a brand-new Telegram channel is approved for the Flipkart
campaign straight away (`affiliated: false` in the API answer means "not approved yet", and the agent then skips the deal).

## What runs on its own once the key is saved

`05-deals/site/src/bot/affiliate.py`, called by `channel.py` before every pass (`deals-poster.yml`, 5 slots a day):
1. For each deal that has a `product_page` but no typed `https://` link, it asks Cuelinks for an affiliate link.
2. It uses the link only if Cuelinks says it earns (`affiliated: true`).
3. It follows the link's redirects and checks they end on the **same store and product id** as the product page.
4. The link goes into the post (`#ad` line first, as always). A deal that fails any step is skipped with a warning;
   the other deals still post. Deals with a link typed by hand (e.g. an EarnKaro link) are left as they are.
5. The key is read only from the GitHub secret, sent only in the request header, and never printed or saved.
Tests: `python3 -m unittest test_affiliate.py` (dummy key, no network; also in CI).

## Akhil's one-time setup (laptop, about 15 minutes; Claude cannot do it: it is an account in his name)
1. Sign up as a publisher at cuelinks.com with the business Gmail, and add the Telegram channel as a channel.
2. Open cuelinks.com/api-key, create a key with the scopes `write:links` and `read:campaigns`.
3. GitHub → kalpa-labs → Settings → Secrets and variables → Actions → New repository secret:
   `CUELINKS_API_KEY` = the key. Optional second secret `CUELINKS_CHANNEL_ID` = the channel's number in Cuelinks.
4. Tell Claude "Cuelinks key saved": Claude runs the poster's full-day dry run (Actions → b5 deals poster → day)
   and reports whether Cuelinks marked the links as earning.
Never paste the key in chat.

## Stores beyond Flipkart (checked 13 Dec 2026)
Read from each store's Cuelinks campaign page ("Payout Upto" is a ceiling; real per-category rates need a login),
second source EarnKaro's own store pages. No store reached three agreeing sources, so treat rates as approximate.

| Store | Cuelinks payout (upto) | EarnKaro page | Cookie | Telegram via Cuelinks | Agent makes links? |
|---|---|---|---|---|---|
| Flipkart | 7.2% (title says 12%) | up to 7.5% | 30 min | Yes | Yes |
| Amazon.in | 3.8% | Amazon's own table varies by category | 1 day | Yes (organic; no cloaking) | Yes, full link, never shortened |
| Tata CLiQ | 3.6% (title says 5.4%) | 3.8% | 7 days | Yes | Yes |
| boAt | 7.2% | 8.5% | 1 day | Yes | Yes |
| Myntra | 8.55% | 4-10% | 1 day | No ("not shared or promoted on Telegram") | No: EarnKaro app link only |
| Ajio | 10.8% | 5-11% | 1 day | No (social and API traffic disallowed) | No: EarnKaro app link only |
| Nykaa | 5.04% | 2-4% | 7 days | No (social disallowed) | No: EarnKaro app link only |
| Croma, Reliance Digital, JioMart, Mamaearth, Shopsy | paused by the store on Cuelinks | | | | No |
| Pepperfry, FirstCry | flat ₹ per sale | | 30 days | No | No |
| Meesho | not on Cuelinks | | | | No |

Open: Amazon's own Nov 2026 fee page may now show lower rates than rates.json (e.g. beauty 6.4% vs 8%); re-check
before ranking Amazon beauty deals higher. Cuelinks' own cut is "nominal", no percentage published.

## Short links (17 Dec 2026)
Akhil: the long tracking links "look fishy", shorten them and show them with the product. Checked options:
- **Cuelinks' own short link (used).** `links/convert` with `shorten: true` returns `short_url` on clnk.in with a store prefix,
  e.g. `https://fkrt.clnk.in/xY7z` (developers.cuelinks.com/docs/reference/links/convert, read 17 Dec 2026). Same network,
  same channel id and subid, so tracking stays intact. Cuelinks' terms (cuelinks.com/terms, read 17 Dec 2026) have no
  clause against redirects or short links. `picker.py` asks for one per offer and keeps it only if its redirects land on
  the store; otherwise the long link stays. Posts show the short link under the product plus the Open-the-offer button.
- **Amazon: never shortened or redirected by us.** Amazon's linking rules bar links that make it "unclear that you are
  linking to an Amazon Site" and disqualify sales sent through an intermediate site's automatic redirect (Associates
  Program linking requirements, §4(v), §4(w), §2(e), read 17 Dec 2026). Amazon's own amzn.to is the only short form.
- **Kalpa's own short link (Akhil's pick, 17 Dec 2026: "Use that").** `https://kalpalabs.dpdns.org/go/<code>` is one
  rule in `00-hq/site/netlify.toml` that forwards to `https://clnk.in/<code>`, so no per-deal deploy and no link list;
  tracking stays with Cuelinks' short link. `picker.py` uses the /go/ address only after checking that it really
  redirects to that clnk.in code, so until the site deploy carries the rule, posts keep the clnk.in link. Only clnk.in can
  be reached through /go/, and the post gate accepts only `/go/<code>` on Kalpa's site. Never for Amazon (rule above).
  Limit: dpdns.org is a free subdomain; a Kalpa .in domain would look more trusted later.
- **Public shorteners (bit.ly etc.): no.** A third party sees every click and they are widely used in spam;
  `affiliate.short_link` refuses anything that is not clnk.in.

## Amazon Associates India (17 Dec 2026)
- Akhil's own Associates account; tracking/store ID `kalpalabs21-21` (not a secret: it shows in every Amazon link).
- `affiliate.py` makes `https://www.amazon.in/dp/<ASIN>/?tag=kalpalabs21-21` from a deal's `product_page`, with no network
  call and no Cuelinks; any typed amazon.in link gets our tag (another tag is replaced). No UTM, no short or redirecting link.
- Every Amazon post carries the Operating Agreement s.10 statement "As an Amazon Associate I earn from qualifying purchases."
  next to the link (affiliate-program.amazon.in/gp/associates/agreement, read 17 Dec 2026). Prices keep their "as of" time
  and "may change" line (s.11.3.3 item 14).
- Override for a new ID: env/secret `AMAZON_ASSOCIATE_TAG` (format name-21).

## Amazon straight through Associates (23 Dec 2026)
- Akhil: "Yes, use my tag". Amazon is no longer waited for on Cuelinks (campaign 817 has been pending since 13 Dec, and
  `picker.py` skipped it anyway because Amazon links may not be shortened). Up to 23 Dec no Amazon link had been posted.
- `picker.amazon_direct` adds one Amazon post a day: one of Amazon's own deal pages from `picker.json` `amazon_pages`
  (today only Today's Deals, `https://www.amazon.in/deals`), with `?tag=kalpalabs21-21`, full link, never shortened,
  redirected or UTM-tagged, and the s.10 statement next to it. A page repeats at most every `amazon_repost_after_days` (3).
- Nothing is read from Amazon: no scraping, no price, no percent, no end date. The post says prices are on Amazon's page
  and that we did not check item prices. Titles are our own plain words; the gate refuses numbers in them.
- Product deals with an amazon.in `product_page` in `deals.json` still get the tagged `/dp/<ASIN>/` link (PR 101).
- Not checked from here: the Associates account's own list of websites and apps (Associates Central cannot be opened
  from the agents' browser). Amazon reviews the account after 3 qualified sales; the Telegram channel should be on that list.
