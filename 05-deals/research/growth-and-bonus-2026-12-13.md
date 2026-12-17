# Telugu Deals: what grows a deal channel, and what the Cuelinks bonus needs (13 Dec 2026)

Read-only research by two agents plus the live Cuelinks feed probe (CI run 49102727178). Every number says how many
sources back it. "Single source" and "unverified" mean exactly that; don't present them to Akhil as fact.

## Findings that change the plan
1. **Only Cuelinks sales count toward the Cuelinks bonus.** EarnKaro is a separate network, so EarnKaro Flipkart posts
   (Monday's cooker and power bank) earn EarnKaro money, not bonus progress. Flipkart on Cuelinks is paused (coordinator,
   13 Dec); Amazon India access is pending. Today the bonus can only come from boAt and Tata CLiQ.
2. **The slab table itself is not on any public Cuelinks page** (agent 1 searched; unverified). It is from Akhil's
   Cuelinks screenshot/dashboard. Also unknown: whether "commission" means pending or validated. Cuelinks' help centre
   says merchants validate about 60 days after the sale and returns/cancellations don't count. Ask Cuelinks support.
3. **The Cuelinks Offers API is the clean daily source** (developers.cuelinks.com/docs/reference/offers + changelog,
   offers API added 27 Mar 2026). Our key reads it (probe 13 Dec: boAt 2 deals + 7 coupons, Tata CLiQ 9 deals + 6
   coupons, Amazon 0 while pending). Offers are store-wide sales/coupons with **no item price**.
4. **boAt's terms forbid bots reading prices** (boat-lifestyle.com/pages/terms-of-use cl. 6.2(b), 6.2(e), 10.3, read
   12 Dec) even though robots.txt allows its Shopify JSON. So we never poll boAt prices; offer posts say plainly that
   item prices were not checked. Tata CLiQ terms page is JavaScript-only (unread; assume similar).

## Key numbers
| Claim | Value | Sources |
|---|---|---|
| boAt on Cuelinks | up to 6-7.2% (page also shows 6.75-8.5%), cookie **1 day**, organic social only, only Cuelinks/on-site coupons pay | Cuelinks boAt campaign page (single) + our API: access open |
| Tata CLiQ on Cuelinks | 3.6% (header says up to 5.4%), cookie **7 days**, organic social only | Cuelinks campaign page (single) + API: access open |
| Flipkart cookie | 30 minutes | Cuelinks Flipkart page + EarnKaro blog (2) |
| Amazon India cookie | 24 h | FluxNote + Lilach Bullock (2) |
| Telegram reach (views / subscribers) | median 17.5%; 19.5% for 1k-5k channels | ppc.world study of 88,888 channels (Nov 2026) + telegramadsanalytics 10-40% range (2) |
| Link click rate | 3-5% (paid consumer ads; no organic deal-post figure exists) | telegramadsanalytics (single) |
| Affiliate click-to-sale, India | about 2% | IAMAI affiliate report; Cuelinks blog 1-3% global (2, rough) |
| boAt revenue per unit | about ₹900 (estimate: ₹3,073 cr / 34M units FY25) | Business Standard + ipocentral (unit count single) |
| Big Indian deal channels | TrickXpert 949k, FRCP 701k, tech24deals 353k | EarnKaro list (single, dates conflict) |
| Telugu deal channels | "Telugu Tech TV Deals" exists; size unknown | GrabOn (single) |

## What each slab needs (sales = target / rate; orders at assumed order value; clicks at conversion)
| Target | boAt 6% sales / orders (₹1,000 AOV) | Tata CLiQ 4.5% sales / orders (₹1,500 AOV, unverified) | boAt clicks at 1% / 2% / 4% |
|---|---|---|---|
| ₹1,001 | ₹16,683 / 17 | ₹22,244 / 15 | 1,700 / 850 / 425 |
| ₹3,000 | ₹50,000 / 50 | ₹66,667 / 45 | 5,000 / 2,500 / 1,250 |
| ₹5,001 | ₹83,350 / 84 | ₹1,11,133 / 75 | 8,400 / 4,200 / 2,100 |
| ₹8,000 | ₹1,33,333 / 134 | ₹1,77,778 / 119 | 13,400 / 6,700 / 3,350 |

Clicks per subscriber per month = posts x reach x click rate: low 150 x 12% x 2% = 0.36; mid 300 x 17.5% x 4% = 2.1.
So ₹3,000 needs ~1,200 average subscribers (mid) all month; ₹5,001+ needs traffic from outside the channel too
(WhatsApp, Shorts, Instagram, a Google-indexed deals page). **Honest read: ₹1,001 slab (+₹850) is realistic from near
zero; ₹5,001 (+₹2,000) needs the outside traffic plan to work well and is a stretch, not a forecast.**

## Sale calendar to 12 Jan 2027
- Flipkart Buy Buy 2026 from 5 Dec, end date not announced (Digit, NewsBytes, Zoutons: 3).
- Amazon New Year sale ~26-27 Dec: unconfirmed (DesiDime only).
- Republic Day 2027 sales not announced; last year Amazon 16 Jan, Flipkart 17 Jan (aboutamazon.in, trak.in), so likely after 12 Jan.
- boAt / Tata CLiQ: no announced dates. The picker reads new offers daily, so a sale shows up by itself.

## What is not allowed (and our rule)
- Telegram ToS: no spam, no misleading giveaways (scam label, members removed). Bought members: not named in ToS
  (unverified) and they never buy, so: never.
- Cuelinks/boAt: no paid social ads or brand-keyword bidding with these links (boAt takes the month's commission).
  Unusually high conversion triggers traffic checks.
- Posting our links in other people's groups: only where that group's own rules allow it, and only by Akhil.
- ASCI (Apr 2025 guidelines + FAQ): upfront label, "#ad" is safe; our posts already start with it.

## Sources (opened 13 Dec 2026)
cuelinks.com/campaigns/boat-affiliate-program · cuelinks.com/campaigns/tata-cliq-affiliate-program · cuelinks.com/campaigns/flipkart ·
cuelinks.com/terms · cuelinks.com/blog/telegram-channel-monetization-generate-affiliate-marketing-revenue/ ·
cuelinks.zohodesk.com/portal/en/kb/support-center/validations-payment · developers.cuelinks.com/docs/reference/offers ·
developers.cuelinks.com/docs/changelog · boat-lifestyle.com/robots.txt · boat-lifestyle.com/pages/terms-of-use · tatacliq.com/robots.txt ·
earnkaro.com/blog/loot-deals-telegram-channels/ · earnkaro.com/blog/telegram-affiliate-marketing · fluxnote.io guides ·
lilachbullock.com/amazon-associates-india/ · ppc.world/news/ohvat-postov-v-telegram-za-polgoda-vyros-na-11-issledovanie/ ·
telegramadsanalytics.com/info/view-rate · telegramadsanalytics.com/info/ctr · postmypost.io best time to post on Telegram ·
iamai.in affiliate marketing report · bain.com/insights/how-india-shops-online-2026/ · business-standard.com boAt FY25 ·
ipocentral.in boAt UDRHP · grabon.in Telegram stats + loot channels · desidime.com/join-telegram · desidime.com upcoming Amazon sales ·
zoutons.com December 2026 sale calendar · digit.in Flipkart Buy Buy 2026 · aboutamazon.in Great Republic Day Sale 2026 ·
trak.in Flipkart Republic Day 2026 · ascionline.in influencer guidelines (Apr 2025) + FAQs · telegram.org/tos/in ·
openrouter.ai/docs/api-reference/limits · affiliate.flipkart.com/api-docs · affiliate-program.amazon.com/creatorsapi docs
