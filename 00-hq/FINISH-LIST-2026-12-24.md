# Kalpa Labs finish list, 24 Dec 2026

One list for every world and product. Checked on 24 Dec 2026 between 09:30 and 10:30 UTC against:
- **Live:** Netlify deploy 6b2b1a3f, published 23 Dec 01:11 UTC (6:41 AM IST), built from commit fba74bc6.
- **Main:** commit c63421f7 (24 Dec 09:39 UTC). Main is **759 commits ahead of live**.
- **Open PRs** and their CI, the latest run of every GitHub workflow on main, and local tests that need no browser.
Live pages were read fresh (Firecrawl, no cache) and in a browser at phone size (500 px is the browser's minimum).
Nothing was paid, signed into, merged or deployed for this list.

Who: **Akhil** = only he can do it. **Claude** = code work. **Platform** = an outside review.

## 1. What blocks real money today (fix first)

1. **Photo Studio takes money but delivers nothing.** `/apps/pay/photo-in/` (₹99, Razorpay) is live and working. After paying,
   "Save your photo now" goes to `/apps/photo/`, which is a 404. The deploy leaves out `/apps/` (`stage_apps: false`), but the
   catalog still has `photo-in` on sale. **Next:** take `photo-in` and `photo-intl` off sale until the app is live. (Claude
   prepares; goes live with the next deploy.)
2. **No exam kit can be bought.** Every kit page says "Payment page opens soon". Two causes: the live pay page was built before
   `KIT_SALES=on` was set (23 Dec evening), and the kit shop on main still has `checkout: false`, so no Buy button exists even
   after a deploy. **Next:** turn the shop's checkout on (Claude, waits on Akhil's go to sell), deploy, then Akhil's ₹199 test buy.
3. **The live site is the 23 Dec morning build.** The midnight deploy did not run: autoship held it because 2 changes need
   Akhil's `/shipgo` (PR 241 Search Console tag, PR 242 Tab Lifeboat privacy page). The white design, kit email and every fix
   since 23 Dec morning are merged but not live. **Next:** Akhil sends `/shipgo` in the Kalpa bot (or says yes here).
4. **The old demo site kalpa-botbhai.netlify.app is still public.** Dark theme, still sells a "WhatsApp bot", and shows
   internal details to clients (Supabase, Groq, Netlify Functions, test counts, a "lead finder" section). **Next:** replace it
   with a redirect to `/botbhai/` (Claude prepares; the deploy to that separate site needs Akhil's yes).
5. **Tab Lifeboat store listing says "no analytics"**, but its privacy policy describes optional PostHog usage counts (off until
   the user says yes). Its privacy and terms links point to the github.io copy, which shows the repo name. **Next:** fix the
   listing text and links to the kalpalabs.dpdns.org pages after the deploy (store dashboard, Akhil or the store service account).

## 2. Every product

| Product | Works end to end for a buyer today | Built, not merged or not live | Broken or missing | Single next step | Who |
|---|---|---|---|---|---|
| Company site (home, legal, chat) | Home, legal pages, AI chat, pilot form | White design (PRs 209/207), Search Console tag (241), TLB privacy (242), 114 site files | Deploy held; Netlify "build your own site" widget in every page's code (check on a phone); llms.txt out of date; home Tab Lifeboat card links to itself | `/shipgo` | Akhil |
| Exam kits ₹199 (6) + bundle ₹499 + institutes ₹99 | Read kit pages, free notes, free tracker. **Cannot pay** | Kit mailer and Netlify settings (set 23 Dec) | Shop `checkout:false`; pay page closed on live; empty "Reviews from verified buyers" block; Telegram "opens soon" on kit pages but notes link a live channel; SSC CGL 117 vs 126 topics | Checkout on + deploy + ₹199 test buy | Claude, then Akhil |
| Free study tracker `/kits/app/` | Works, no sign-up | Small fixes on main | Not linked from `/kits/`; shows "Kit unlocked" to everyone | Link it from `/kits/` | Claude |
| Study app (new) | Not live | PR 251 (54/54 tests) | No privacy, terms or support links in the app | Add those links; Akhil's look and prices | Claude, then Akhil |
| Photo Studio ₹99 / $4.99 | **Pay, then 404** | PR 250 rebuild (68/68), PR 157 | App not on the live site; $4.99 page says abroad "opens soon" (PayPal keys not set) | Off sale now; then PR 250 with `/apps/` live after Akhil's look | Claude, then Akhil |
| Kalpa QR / QR stand ₹399 / QR Pro | Not live (`/apps/qr/` 404) | PR 249 QR Pro (76 tests pass) | Prices and short domain are placeholders | **Merge PR 249 before PR 250** (250 alone would put Photo Studio v2 live without a go) | Akhil |
| Telugu naming kit ₹199 | Not live, off sale | — | Needs enough checked names per syllable | Name checks | Claude |
| Bhasha Kids pack $9.99 | Not live, off sale | PR 156 | Native-speaker word check | Native-speaker check | Akhil |
| BotBhai (salon bot) | Read pages, live AI chat answers prices, contact form | PR 252 salon booking (51 of 52 tests) | No WhatsApp number or Meta approval; one PR test fails at some hours of day; sticky bar covers the chat on a phone; pages promise "stop with one WhatsApp message"; annual plan names a "Pro" plan that doesn't exist; prices INR only | Meta business + WhatsApp number | Akhil (Meta), Claude (page fixes) |
| Tab Lifeboat (free) | Install from Chrome store (v2.7.1, 4 users); save and restore work | 2.8.0 Pro (PR 248, 335 tests pass), PR 255, 224, 171 | Pro checkout is Dodo only (no Razorpay/PayPal); listing "no analytics" claim; github.io links; site tap sweep failed 22 Dec | Akhil's go on 248/255, then store upload | Akhil, platform (Dodo, store review) |
| SearchMyAIChats | Nothing (404) | PR 247 rebuild (its test job fails: model download refused), 216, 204 | Listed in Terms though not on sale | Fix PR 247's test; Akhil's look | Claude (rebuild thread), Akhil |
| Telugu Deals channel | Channel posts run daily | — | Calculators site not hosted; cleanup job failed 17 Dec | Pick a host and domain for calculators | Akhil |
| Map Story skill ₹299, video ₹499 | **On sale and working** (pay pages open) | PR 259 full rebuild (studio, live data, Pro) | "PayPal from abroad" line while abroad pay "opens soon"; pay page header link goes to the download page | Akhil looks at PR 259 | Akhil |
| Chart Story ₹299, bundle ₹499 | **On sale and working** (inside `/map-story/`) | PR 260 full rebuild (own app) | `/chart-story/` 404 on live | Akhil looks at PR 260 | Akhil |
| Ledger Peaks ₹4,999 | Not live | PR 261 rebuild (X-ray + pack, live price feed) | USD price undecided ($149 suggested vs $299 in catalog) | Akhil looks; USD price | Akhil |
| Agent team template ₹299/$9, ₹499/$15 | Not live; Terms list it | PR 262 storefront + signed download | Sold zip must be uploaded to the private store | Akhil looks; zip upload | Akhil |
| PinVeil | Not live (kept off on purpose) | PR 263 (API 2.1, admin, billing) | Needs its two secret keys and a domain | Akhil looks; keys + domain | Akhil |
| JobCard | Parked (6 Nov) | — | — | none | — |

## 3. Running systems (not sold, must keep working)

| System | State | Next step | Who |
|---|---|---|---|
| Gold bot (demo) | Daily jobs green (demo report, forecast, shadow advisor, quant plan) | Real-money guards v2.1/v2.2 sit on branch `gold-v21-guards` with **no PR**; open one and run on demo | Claude (gold thread) |
| Company brain | `brain-watch` failing: the Cloudflare Workers AI backup model doesn't answer (401) | Check the Cloudflare token | Akhil |
| Agents, marketing, notion sync, health checks, backups | Green on their latest runs | — | — |
| Kit link checker | Failing: ssc.gov.in blocks GitHub's runner (links are fine) | Mark that host "bot-blocked" instead of failing | Claude |
| Deals cleanup | Failing since 17 Dec | Fix `cleanup.py` | Claude |
| Phone tap sweep, Tab Lifeboat site | Failing (small tap targets on the github.io copy) | Enlarge those links or retire the github.io copy | Claude |
| Main CI ("Kalpa quality") | All 15 jobs green on 24 Dec | — | — |

Open PRs with red CI not covered above: 254 (KDP factory: dependency audit flags pillow, pypdf, weasyprint pins), 178
(Serverless test bot), and 173 has a merge conflict.

## 4. Claims that don't match the product (fix before any promotion)
- Terms list products with no page and USD prices nobody sees (naming kit, Bhasha Kids, QR stand, agent template, SearchMyAIChats Pro, Tab Lifeboat Pro). Terms do say "on sale only when its page shows a working buy button".
- Map Story order page: "or with PayPal from abroad" while abroad payment "opens soon".
- Photo Studio $4.99 page shows a dollar price but can't take dollars yet.
- BotBhai: "stop with one WhatsApp message" and "Akhil replies personally on WhatsApp" before WhatsApp is live; "Pro" plan named but not offered.
- Home says "4 products", BotBhai page says "6".
- Tab Lifeboat store: "no analytics".

## 5. Gaps code can close (Claude, now)
1. Take `photo-in` and `photo-intl` off sale until Photo Studio is on the live site.
2. Kit pages: add the Buy button path behind the shop switch, link the tracker from `/kits/`, hide the empty reviews block, make Telegram text consistent, align the SSC CGL topic count.
3. Site text: fix the home Tab Lifeboat link, product count, Map Story PayPal line, BotBhai WhatsApp and "Pro" lines, refresh llms.txt.
4. BotBhai page: stop the sticky bar covering the chat on a phone.
5. Old demo site: a one-page redirect to `/botbhai/` ready to deploy.
6. Study app (PR 251): privacy, terms and support links. BotBhai PR 252: the time-of-day test. (Told to the thread that owns them.)
7. Kit link checker and deals cleanup jobs.
8. The five rebuild PRs (259-263): get every CI check green.

## 6. What only Akhil can do
- `/shipgo` (or a yes here) so the held deploy goes live.
- Go to open kit sales (checkout on), then the ₹199 test buy.
- Look at each rebuilt product (screenshots coming) and say go; prices for Map Story Pro, Chart Story Pro, Ledger Peaks in USD, QR Pro, study app.
- PayPal keys in Netlify once PayPal verification clears; Dodo verification (platform).
- PinVeil keys and domain; agent template zip upload; Cloudflare token for the brain.
- Meta business and a WhatsApp number for BotBhai.
- Chrome store listing text and links for Tab Lifeboat.
- Hosting and a domain for the deals calculators.
