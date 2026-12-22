# Worldwide readiness: every Kalpa product, for buyers anywhere (22 Dec 2026)

Akhil, 22 Dec 2026: "Not to India if I say or build anything it for whole world" and "All our products are world wide so prepare them accordingly".

This file is the one list each product's owner works from. The shared pieces are built (PR `worldwide-ready-2212`); each product thread adopts them in its own PR. Nothing here goes live without Akhil's go (CLAUDE.md rule 9). Payments, accounts, VAT choices and legal sign-off stay with Akhil.

Research behind it (read 22 Dec 2026, each rule from an official page plus a second source, key ones checked a third time):
- `00-hq/research/worldwide-2026-12-22/legal-tax.md`: EU, UK, US and India rules for selling digital products abroad.
- `00-hq/research/worldwide-2026-12-22/usd-prices.md`: 3-5 competitors per product with their own USD prices and links.
- Exchange rate used for comparisons: 1 USD = 92.79 INR (Wise, 22 Dec 2026).

## 1. The four facts that shape everything

1. **EU and UK charge VAT on our digital sales from the first sale.** The EU's €10,000 threshold applies only to EU-based sellers; a non-EU seller of downloads, apps or unlocks to EU consumers owes VAT from the first euro (non-Union OSS). The UK has no threshold for overseas sellers of digital services either. Sources: Danish tax agency, "About the non-Union scheme" (skat.dk) and Irish Revenue, "Non-Union scheme" (revenue.ie); gov.uk, "VAT rules for supplies of digital services to consumers". **Plain PayPal does not handle this; a merchant of record does.** Paddle 5% + 50¢ (paddle.com/pricing, checked 22 Dec), Dodo Payments 4% + 40¢ plus 1.5% for non-US cards, Gumroad 10% + 50¢ (fees in legal-tax.md section 5). Lemon Squeezy is closed to new sellers.
   - **Decided 22 Dec 2026 (Akhil: "Yes, use Dodo"):** EU, EEA and UK buyers pay through Dodo Payments, the seller of record, which charges and pays their VAT. Razorpay stays for India, PayPal for everyone else. Built in the shared app checkout (`_apps/dodo.mjs`, `/apps/api/dodo-checkout`, `/apps/api/dodo-confirm`, `/apps/api/dodo-webhook`): the pay page reads the visitor's country and shows Dodo, with the 14-day box, to EU, EEA and UK buyers; PayPal refuses them. Until Dodo approves Akhil and the keys are set, those visitors see "Paying from the EU, EEA or UK opens soon" and nothing is charged; `/api/region` holds them (`hold: true`) until then too.
2. **EU and UK buyers have a 14-day right to cancel.** For something delivered straight away (download, unlock) they lose it only if, before paying, they tick an unticked box agreeing to delivery now and accepting that they lose the right, and the order email repeats it (EU Directive 2011/83 Art 16(m); UK CCRs reg 37). Subscriptions: refund the unused part if cancelled in the first 14 days. Since 19 June 2026 the EU also wants an online "withdraw from contract" function with a confirm step and an emailed receipt (Art 11a, Directive 2023/2673). Terms and refund pages now say all this (version 1.1); the checkout box and the order-email line are per product, below.
3. **UK subscription rules start 1 Jan 2027** (DMCC Act 2024 regulations): key facts at checkout, reminders about every 6 months, an online cancel button, an end-of-contract email. Only Tab Lifeboat sells subscriptions.
4. **India side is light at our size.** Below ₹20 lakh turnover no GST registration is needed, exports included; no LUT needed while unregistered. PayPal India takes 25+ currencies, pays out to the bank daily, needs a purpose code set, fee 4.40% + fixed fee + 3% conversion; FIRA is now weekly and free. Razorpay international cards: switch on in the dashboard, 3% + GST, charged in 160+ currencies, settled in rupees, purpose code needed for FIRS.

## 2. Shared pieces built in this PR (adopt them, don't copy them)

| Piece | What it does | How to use it |
|---|---|---|
| `GET /api/region` (`netlify/functions/region.mjs`) | Visitor's country from Netlify's own geolocation (`context.geo.country.code`); answers `{country, region: "in" or "intl", hold}`; never stored or cached; 30 a minute per visitor | Called by `/region.js`; nothing else needed |
| `/region.js` | Shows rupees in India and US dollars elsewhere; falls back to the browser time zone; a visitor can switch and the choice stays on their device; shows dates in the visitor's own time zone | `<script src="/region.js" defer></script>`, then `data-region-only="in"`/`"intl"` on the two buy buttons, `data-price-in="₹299" data-price-intl="$9"` on a price, `data-hold-hide` on the PayPal button, `<p data-hold-show hidden>Paying from the EU or UK opens soon. Indian cards and UPI work now.</p>`, `<button type="button" data-region-switch></button>`, `<time data-local datetime="2026-12-28T10:00:00+05:30">28 Dec, 10:00 AM IST</time>` |
| Legal pages v1.1 | Terms: PayPal for buyers abroad, the EU/UK hold, "Buyers outside India" (local law kept, 14-day right, how to cancel), Rome I wording in "Law and courts". Refunds: "Buyers outside India" (PayPal refunds, 14-day rule, email us before a chargeback). Privacy: PayPal, country-for-prices, "If you live outside India" (GDPR/UK GDPR basis, rights, regulator, transfers, US no-sale + Global Privacy Control) | Product rows still live in `00-hq/tools/legal_pages.py`; regenerate with `python3 00-hq/tools/legal_pages.py` |
| SEO | Home page schema now says `"areaServed": "Worldwide"` | Pages that sell abroad: put both offers in JSON-LD (`priceCurrency` INR and USD) |
| Tests | `node --test 00-hq/site/tests/region.test.mjs` (6 tests, in the Kalpa quality workflow) | Add your page to `test_tap_sweep.py` as usual |

**The EU/UK checkout box (every instant-delivery product).** Above the pay button, for `intl` visitors, an unticked box; pay stays disabled until it is ticked:
> "I want my purchase delivered now, and I understand that I lose my 14-day right to cancel once delivery starts."

Then repeat that sentence and the date in the order email or the after-payment page. Record the tick with the order (PayPal `custom_id` or the sale record) so a dispute can be answered. PayPal Seller Protection covers digital goods only for "unauthorised" claims, and only with proof of delivery (legal-tax.md section 8), so log delivery time too.

## 3. Product by product

Status words: **Ready** = nothing more needed for buyers abroad; **Needs work** = list below; **Doesn't fit abroad** = say so on its page. Proposed prices are proposals from competitor data. **Decided 22 Dec 2026:** Akhil said yes to every USD price in this table ("yes and merge all"), and to Ledger Peaks' India audit at ₹4,999; PinVeil takes Free / $19 / $49 a month. Record: `00-hq/DECISIONS.md`.

| Product (owner) | Abroad status | What's missing | Proposed USD (competitor prices, verified on their own pages) |
|---|---|---|---|
| Exam kits, 6 kits + bundle (`03-kits/shop`) | Needs work. Content stays India-only (Indian exams); buyers abroad are Indians living overseas | Kit checkout is rupees-only Razorpay (`_kits/pay-core.mjs`). Fastest: Akhil switches on Razorpay international cards (dashboard, purpose code), then the kit page says "Paying from abroad? International cards work, charged in rupees". A USD kit later = a `-intl` item through the app PayPal path plus email delivery. EU/UK checkbox | **$9.99 a kit**: Gumroad study trackers $7-$9.99; MCAT tracker sheet $25 on Etsy; no Indian exam brand sells in USD |
| Tab Lifeboat (PR 147) | Needs work | Decide who takes payment: the Dodo setup in `_tlb/core.mjs` is a merchant of record (handles EU/UK VAT); PayPal alone does not. UK subscription rules from 1 Jan 2027 (reminders, cancel button, end email). EU withdrawal function. Store: Distribution set to all regions; `_locales` for the top store languages | **$4 a month, $36 a year, $19 lifetime; drop the weekly plan** (none of 8 rivals sells weekly; $1.99 a week is about $8.60 a month): Toby $6/mo, Workona from $7/mo, tabExtend $8/mo, Tabs Outliner $15 once, TabGroup Vault $39 lifetime |
| AI Chat Vault (PR 143) | Needs work | Adopt `/region.js`; EU/UK checkbox; PR 143 also edits the legal pages: after both merge, rerun `python3 00-hq/tools/legal_pages.py` | **$9.99 once** (now $4.99, half the cheapest rival): ChatExports $10 once, ChatGPT Exporter $19.99 lifetime, ChatShelf $20 once |
| Map Story (PRs 158, 161) | Nearly ready: `mapstory-intl` ($9) and the video ($15) are in the catalog | Swap the commented-out PayPal button on `/map-story/` for `data-region-only="intl" data-hold-hide`; EU/UK checkbox for the skill; video: cancel any time before work starts (terms now say so); English subtitles already there | **Skill $9 (keep); video $20**: Fiverr route-map gigs start $5-$85, median $20 across 12 gigs; mult.dev 5-video pack $8.90; Animaps $5 a video |
| Chart Story (PR 158) | Needs work | Same as Map Story once a price exists | No price yet; follow Map Story |
| PinVeil (PR 155) | Needs work | Name, domain and price wait on Akhil; shuffled keypads are free on npm and pub.dev, so value must come from the encrypted Phone Veil, kiosk use and support | **No price proposed**: no paid comparable found (vue-numeric-keypad, react-random-numpad, Flutter random_number_keypad are free) |
| Kalpa Photo Studio (PR 157) | Nearly ready: `photo-intl` $4.99 in the catalog, PayPal off until keys | EU/UK checkbox; add the visitor's country rules (Schengen, UAE work in PR 157 already) | **Keep $4.99 / 30 days**: Visafoto $9, PhotoAiD $13.95, Passport Photo Online $16.95 |
| Bhasha Kids (PR 156) | Nearly ready: $9.99 in USD only | Rupee price for India is missing (catalog has USD only); EU/UK checkbox; kids' data stays on device (good for GDPR) | **Keep $9.99 once**: Kutuki $24.99/yr, Hindi Kids app $44.99/yr, Dinolingo $199/yr |
| Telugu naming kit (Jyotish) | Needs work: rupees only, not on sale | Add a `naming-kit-intl` item; time zone of birth must be asked (diaspora births) | **$9.99 abroad**; India ₹299-499 worth considering (now ₹199): Etsy nakshatra name PDF about $15, AstroMedha ₹499, AstroSight ₹999 |
| Agent template (`00-hq` agent-template-pack) | Needs work | Not on sale; needs a `-intl` item | **$19** (now $9): Gumroad AI Agent Kit $29, n8n bundle $25, CrewAI Launchpad $49. Setup call: no data, keep $15 |
| BotBhai (`01-botbhai`) | India-first service sold by signed agreement | Abroad means English-first pages, WhatsApp Business rules per country, and a quote in USD; EU/UK business buyers are a different VAT case (business-to-business, usually reverse charge: **unverified**, check before quoting) | **$49 a month + $99 setup; Lite $29 a month**: GlossGenius AI Reception $50/mo, ManyChat Pro $29-39/mo, Tidio $33/mo |
| Ledger Peaks (`06-finops`) | Needs work | Copy is about rupees and India's DPDP law; for the world lead with cost per customer and the EU AI Act evidence pack; site schema says `areaServed: IN` | **Audit $299; then $49 / $149 / $299 a month** (now ₹1,999-7,999 ≈ $22-86): Langfuse $29 / $199 / $2,499, Helicone $79 / $799, LangSmith $39 a seat |
| Kalpa QR + printed stand (`08-microapps/qr`) | **Doesn't fit abroad** for the stand (posted from Hyderabad, UPI code). The free QR maker works anywhere | Say "India only" on the stand order page | None |
| Telugu Deals (`05-deals`) | **Doesn't fit abroad**: Amazon.in deals and an `.in` affiliate tag | Calculators are India tax/SIP rules | None |
| TG TET notes and other free notes pages | Free, India-only content | Exam dates as `<time data-local>` so readers abroad see their own time | None |
| Deploy fix (PR 160) | No change needed | `stage_site.sh` archives all of `00-hq/site`, so `/region.js` and `/api/region` ship with the next site deploy | None |

## 4. What only Akhil can do (laptop, about 30 minutes in all)

1. **Dodo for EU and UK (chosen 22 Dec; verification document sent the same day).** Once Dodo approves: in Dodo, make one product per offer sold abroad at the catalog price (Photo Studio $4.99, Map Story skill $9, video $15, Bhasha Kids $9.99, and any later `-intl` offer), and add the webhook URL `https://kalpalabs.dpdns.org/apps/api/dodo-webhook` for payment.succeeded, refund.succeeded and dispute.lost. Then in Netlify (Functions scope): `APP_DODO_ON=yes`, `DODO_API_KEY`, `DODO_ENV=live` (leave it out to test first), `APP_DODO_WEBHOOK_SECRET` (the secret Dodo shows for that webhook), and `APP_DODO_PRODUCT_<OFFER>` for each product, e.g. `APP_DODO_PRODUCT_PHOTO_INTL`. Tab Lifeboat uses the same Dodo account and key.
2. **PayPal Business keys** in Netlify (`PAYPAL_CLIENT_ID`, `PAYPAL_CLIENT_SECRET`) and the purpose code in PayPal, so buyers abroad can pay.
3. **Razorpay international payments**: switch on in the dashboard and set the purpose code. Lets kits take foreign cards in rupees straight away.
4. **Prices**: done 22 Dec 2026, Akhil said yes to every proposed USD price.
5. **EU representative (GDPR Art 27)**: the exemption covers only "occasional" processing; steady sales may not count, and a representative service costs money. Decide once EU sales open.

## 5. Not checked yet

- Whether a made-for-you video counts as an "electronically supplied service" for EU VAT.
- Business-to-business VAT for BotBhai and Ledger Peaks abroad.
- The privacy page's new section is English only; the Telugu, Hindi, Tenglish and Hinglish sections need the same text (free-model translation, then a native check).
- `/region.js` in a real phone browser: unit tests pass here; the browser check runs in the Kalpa quality workflow's tap sweep once a page uses it (Playwright's browser couldn't download in this session).
