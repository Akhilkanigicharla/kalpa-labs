# BotBhai add-ons: offers, prices with sources, pitches, delivery checklists

_Built 10–11 Dec 2026 (IST) from `00-hq/research/money-ways-2026-11-11.md` (b1 rows 1–4). Prices live in
`docs/sales/prices.json` → `addons`; the client pages under `00-hq/site/botbhai/add-ons/` are generated from it by
`botbhai/tools/addon_pages.py` and checked by `botbhai/tools/test_addon_pages.py`. An add-on with `"approved": false`
shows "Ask us for the price" on its page until Akhil says yes and the flag flips. Status: nothing live (rule 9)._

## 1. The four offers at a glance

| Add-on | Price | Status | Channel today |
|---|---|---|---|
| Starter pack | ₹999 one time | approved 11 Nov 2026 (prices.json `starter`) | owner's own WhatsApp number + Google profile |
| Win-back campaign | ₹999 per campaign; included in Standard and Pro | approved 12 Dec 2026 | owner's own WhatsApp Business app broadcast lists |
| Annual plan | pay 10 months, get 12: Lite ₹9,990, Standard ₹14,990, Pro ₹49,990 a year; setup fee separate | approved 11 Nov 2026 (`terms.annual_prepay`) | n/a |
| Website glow-up | ₹4,999 one time per website | approved 12 Dec 2026; selling waits on the permission form's lawyer check (C74) | owner's own web address |

None of these needs or claims a BotBhai WhatsApp number (still parked, C02).

## 2. Market data (fetched 10 Dec 2026; three-way check where it matters)

**WhatsApp marketing message fee in India (paid by the business to Meta):** ₹0.8631 + 18% GST ≈ ₹1.02 per delivered
marketing message, up from ₹0.7846 on 1 Jan 2026.
1. Meta INR rate file, in `prices.json` (fetched 22 Nov 2026): https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing (the page itself confirms the 1 Jan 2026 India marketing increase and the 1 Oct 2026 service/utility changes)
2. MyOperator, updated 8 Dec 2026: https://myoperator.com/blog/whatsapp-business-api-pricing-india-2026
3. Whautomate, Nov 2026: https://whautomate.com/whatsapp-business-api-pricing-india
4. TeleCRM, updated 3 Oct 2026 (also: resellers land at ₹0.95–₹1.20 a message): https://telecrm.in/blog/whatsapp-marketing-campaigns/

**Tools' per-message prices:** AiSensy ₹1.09 per marketing message (https://aisensy.com/pricing); Go4WhatsUp ₹0.99 (https://www.go4whatsup.com/solutions/whatsapp-campaign-management/).

**Done-for-you WhatsApp campaigns:** Edesy ₹25,000 a month for up to 4 campaigns, about ₹6,250 a campaign, Meta fees extra
(https://edesy.in/services/managed-whatsapp-automation); Fiverr gig $40 for 3 API campaigns with setup
(https://fiverr.com/abdirmarketer/create-your-whatsapp-api-campaigns-for-bulk-whatsapp-marketing-messages-template).
Per-campaign prices for small Indian shops: only these two found, so ₹999 is a judgement inside that range, not a measured market price.

**WhatsApp Business app broadcasts (the route win-back uses today):** up to 256 contacts a list, only people who saved the
business's number receive it, some accounts may see a monthly broadcast limit (WhatsApp Help Center:
https://whatsapp.com/faq/iphone/23782313). The app's broadcasts carry no Meta per-message fee.

**Google Business Profile help (Starter pack comparison):** IndiaMART, 10 sellers, ₹2,000–₹6,000 and all recurring
(monthly or yearly) (https://m.indiamart.com/impcat/maps-optimization-services.html); Fiverr GBP setup $25 one time
(https://fiverr.com/museebsyed/set-up-and-optimize-your-google-business-profile, listing on hold); Fiverr WhatsApp
Business profile + greeting + quick replies $30 (https://fiverr.com/tofunmi_e/setup-whatsapp-business-automation-and-broadcasts);
W3era local SEO from $399 a month (https://www.w3era.com/seo-pricing-local-seo-packages/). ₹999 one time is well under
all of them; keep it (approved).

**Yearly discounts on WhatsApp tools:** AiSensy save 10% yearly (aisensy.com/pricing); Wati "save up to 10%"
(https://www.wati.io/pricing/); Interakt save 20% yearly (https://www.interakt.shop/pricing/?currency=INR). Our 2 months
free = 16.7% off, between them.

**Website redesign in India:** IndiaMART, 30 listings, one-time ₹3,999–₹49,999, most ₹4,999–₹20,000
(https://m.indiamart.com/impcat/website-redesigning-services.html); direct freelancer basic 5–7 page site ₹5,000–₹15,000
(https://dev.to/buildbyravirai/cheap-website-in-india-under-10000-in-2026-6-honest-options-what-you-actually-get-and-lose-2gho);
Weblink India basic site ₹8,000–₹15,000, updated 2 Jan 2026
(https://www.weblinkindia.net/blog/website-designing-company-cost-in-india-pricing-packages-what-you-actually-pay-in-2026);
Hostinger freelancer small-business site ₹10,000–₹80,000, Feb 2026 (https://www.hostinger.com/in/tutorials/website-cost).
Our glow-up is one page from the owner's own content, so ₹4,999 sits at the low end on purpose.

**Not found (no data):** walk-in conversion for a one-time pack; bookings per win-back campaign; uptake of yearly plans
at small Indian shops. The first 3 pilots measure these.

## 3. Pitches (English; Telugu lines need a native read)

**Starter pack.** "For ₹999, once, we make it easy for people to reach you: a WhatsApp link for your Instagram and Google
profile, a QR poster for your counter, ready replies for your usual questions, and a tidy Google profile. No monthly fee.
It takes 20 minutes of your time and you keep control of your accounts."
Telugu: "₹999 ఒకేసారి. మీ కౌంటర్‌కి QR పోస్టర్, WhatsApp లింక్, రెడీ రిప్లైలు, మీ Google ప్రొఫైల్ సరిచేస్తాం. నెలవారీ ఫీజు లేదు."

**Win-back campaign.** "You have customers in your phone who stopped coming. We pick the ones who agreed to hear from you,
write one friendly offer in their language, and set it up in your WhatsApp Business app. You press send. After 7 days
we tell you how many came back."
Telugu: "రావడం మానేసిన పాత కస్టమర్లకు ఒక ఆఫర్ మెసేజ్ సిద్ధం చేస్తాం. మీరే పంపుతారు. 7 రోజుల తర్వాత ఎంతమంది వచ్చారో చెబుతాం."

**Annual plan.** "Already happy after the pilot? Pay for 10 months and use BotBhai for 12. One payment, no monthly reminders."
Telugu: "10 నెలలు చెల్లించండి, 12 నెలలు వాడండి."

**Website glow-up.** "Most of your customers open your website on a phone. We rebuild your old site into one fast, clean page
from your own text and photos, and show you a before and after before you decide."
Telugu: "మీ పాత వెబ్‌సైట్‌ను ఫోన్‌లో బాగా కనిపించేలా మీ సొంత ఫోటోలు, టెక్స్ట్‌తో మళ్లీ తయారు చేస్తాం."

Lead with "more bookings", not "AI" (money-ways tweak).

## 4. Delivery checklists

**Starter pack (3 working days after details)**
- [ ] Get number, price list, timings, address, Google profile name; payment received (one time).
- [ ] Click-to-chat link `https://wa.me/91XXXXXXXXXX` with a prefilled hello; test it opens the owner's chat.
- [ ] QR poster A4 + A5 PDF from the Kalpa QR micro-app (`08-microapps/qr`) and `design/poster-sample.pdf` layout; scan-test on 2 phones.
- [ ] 8 quick replies (prices, timings, location, how to book, parking, payment modes, cancel, thanks) in the owner's chosen language; owner approves the wording.
- [ ] 20-minute sit-down on the owner's phone: add quick replies, update Google profile category, hours, services, description, photos, WhatsApp link. Never take the password or ownership.
- [ ] Send a one-page "what changed" note; offer the free 14-day BotBhai pilot.

**Win-back campaign (2 working days to a ready message)**
- [ ] Owner chooses the offer and end date; written OK kept.
- [ ] Get the list from the owner's register/billing app; keep only people who gave their number to the business; drop anyone who asked not to be messaged; no bought or scraped numbers (rule 4).
- [ ] Data stays with the owner: we work on their device or a sheet they share, delete our copy after the result (DPDP processor role).
- [ ] Write the message (one offer, how to book, "reply STOP to get no more offers"); owner approves the exact text.
- [ ] Set up broadcast lists of up to 256 in the owner's WhatsApp Business app; remind them only contacts who saved their number receive it.
- [ ] Owner presses send on the day they pick. We never send from our side.
- [ ] Day 7: count replies and bookings mentioning the offer; one-page result; remove anyone who replied STOP.
- [ ] Later (once the business has its own WhatsApp Business Platform number): same flow through approved marketing templates, Meta fee ≈ ₹1.02 a delivered message paid by the business.

**Annual plan**
- [ ] Only after the free pilot and the owner's yes.
- [ ] Invoice yearly amount from prices.json (monthly × 10); setup fee 50/50 as usual.
- [ ] Calendar note 30 days before the year ends.

**Website glow-up (5 working days after permission + files)**
- [ ] Signed permission (`docs/glowup-permission.md`) in `owner.json`; tool refuses without it. **Blocked until the lawyer check (C74).**
- [ ] Owner's text, photos, logo only; `glowup/glowup.py` strips GPS/EXIF.
- [ ] Before/after at 360/768/1280 px (`glowup/compare.py`); owner reviews.
- [ ] `test_tap_sweep.py` and `test_seo.py` pass on the new page.
- [ ] Hand over files; help put them on the owner's own domain. Withdrawal: stop and delete within 30 days.
- [ ] Handover checks (added 19 Dec 2026 from the "10 things before you hand over the site" reel; Kalpa's own wording):
  - [ ] The page opens on the owner's own address, and `http://` goes to `https://` (no "Not secure" on a phone).
  - [ ] Tab icon shows (`test_seo.py` row 21) and every photo stays under 200 KB (row 13).
  - [ ] Paste the link into WhatsApp once: the share picture and title show (row 18 checks the tags only).
  - [ ] Every button that reaches the owner (WhatsApp, call, map, any form) tested once from a phone; the test message reached the owner.
  - [ ] Show the owner how to add the site to their own Google Search Console and submit the sitemap (their Google account, not ours).
  - [ ] Visitor counts: none by default. If the owner asks for them, that is a new decision for Akhil (a free, cookie-free counter and a privacy line).
  - [ ] Short handover note plus a 2 to 3 minute screen recording in the owner's language: where the files are, how to change a photo or a line of text, and how to reach us.
- [ ] Monthly care plan after handover: an idea from the same reel, **not offered**. No price until Akhil says yes and the price is checked against market data.

## 5. Waiting on Akhil
1. Done 12 Dec 2026: Akhil said yes to ₹999 a win-back campaign and ₹4,999 a glow-up.
2. Decided by Akhil, 13 Dec 2026: "No refunds after 7 days". The site had said the opposite from 13 to 24 Dec (audit, 24 Dec); the refund page, yearly-plan page and policy pack now follow his rule.
3. C74 lawyer check of the glow-up permission form before the first glow-up is sold.
