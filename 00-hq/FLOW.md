# FLOW: how a customer's data moves through Kalpa Labs (project doc 4, 17 Dec 2026)

Plain words first, then where it lives in code. Picture: `00-hq/design/architecture.md` (what talks to what). Rule for every
new flow: write its line here before it goes live, with where the data is kept and when it is deleted.

| # | What the customer does | Where the data goes | Kept / deleted | Code |
|---|---|---|---|---|
| 1 | Chats on kalpalabs.dpdns.org | browser → Netlify function → free model (Groq, then OpenRouter) → reply; nothing kept unless they ask for a callback with a real name, phone and a yes | callback = a Netlify Forms entry, deleted 12 months after last contact (`privacy.html`); error logs scrub emails and numbers | `00-hq/site/netlify/functions/chat.mjs` |
| 2 | Buys an exam kit | pay page → our server makes a Razorpay order (price from `catalog.json`, email in the order notes) → Razorpay checkout → our server checks the signature and the captured amount → "Payment complete" screen; Razorpay webhook `/kits/api/webhook` (off until Akhil sets its secret) sends Akhil one Telegram line (kit, amount, payment ID, masked email) → Akhil emails the kit | Razorpay keeps the order and payment; the buyer's phone keeps the payment ID (localStorage) so a reload never asks to pay twice; Netlify Blobs keeps which payment IDs were told; no database | `00-hq/site/netlify/functions/_kits/pay-core.mjs`, `_kits/webhook.mjs` |
| 3 | Unlocks a paid app (Photo Studio and others) | same as 2, then a signed unlock is saved in the buyer's own browser | the unlock lives on the phone; clearing site data removes it | `00-hq/site/netlify/functions/_apps/pay-core.mjs` |
| 4 | Uses an offline app (tracker, Jyotish, Bhasha Kids, Photo Studio, Kalpa QR) | stays on the phone (localStorage / IndexedDB); photos and birth details are never sent | each app has its own clear/reset button | each app's folder |
| 5 | Messages a BotBhai business (website chat, Telegram; WhatsApp when approved) | platform webhook (signature checked) → Netlify function → Supabase (RLS on every table) → reply from the business's own setup; bookings pass a Turnstile check | per the business's processor agreement (`01-botbhai/botbhai/web/legal/data-retention.html`) | `01-botbhai/botbhai/core/functions/` |
| 6 | A BotBhai owner opens the dashboard | Bearer key or admin login checked on the server for every call; owner routes send no CORS header | Supabase | `core/functions/activity.js`, `admin.js`, `inbox.js` |
| 7 | Buys a Telugu Deals kit guide | Razorpay webhook (HMAC checked, event id used once) → guide sent | Razorpay + webhook log | `05-deals/site/functions/api/` |
| 8 | Sends a Ledger Peaks X-ray file | form → type and size checked (5 MB) → stored for the review | deleted after 14 days by a daily job | `06-finops/src/api/intake.js`, `00-hq/agent-engine/flows/b6-xray-intake.json` |
| 9 | Installs Tab Lifeboat | tabs and snapshots stay in the browser; optional backup to the user's own Google Drive | uninstalling removes local data; Drive copy is the user's | `04-extensions/src/` |
| 10 | Reviews a kit they bought (off until Akhil sets REVIEW_SECRET and REVIEWS_ASK=on) | kit email link `/review/?p=<payment id>&t=<HMAC token>` → `/review/api/*` checks the token and the sale record in Blobs (`kit-webhook`) → Netlify Blobs store `reviews`, one entry per payment: rating, text (emails and phone numbers removed), chosen name, consent tick, test flag, dates; no email or IP. Kit pages read `/reviews/api/kits/<kit>`: only ticked reviews, every rating | until the buyer deletes it with the same link (or emails support); hidden only via `REVIEWS_HIDDEN` for abuse, personal data or illegal content (`/reviews-policy`) | `00-hq/site/netlify/functions/_reviews/`, `review.mjs`, `reviews.mjs`, `00-hq/site/review/`, `03-kits/shop/reviews.js` |

Inside the company (no customer data): GitHub Actions run the agent team (`00-hq/agents/runner.py`) and lead lists; the
gold bot trades a demo account on Akhil's Oracle server (`07-trading/`); secrets are only in GitHub/Netlify/Supabase
settings that Akhil sets (rule 1).

## Marketing ML (A501, 18 Dec 2026)
In: Wikimedia pageviews (public, CC0), Kalpa's exam calendar, the Upworthy archive (public, CC BY 4.0), and later results of Kalpa's own posts from official APIs (`00-hq/knowledge/marketing/ml/results.jsonl`). Out: trends.json and slot_times.json read by the swarm and the autopilot; no personal data enters or leaves.

## Idea pipeline view (money scout, 23 Dec 2026)
In: `00-hq/status/money-scout.json` (written by the money scout run; shape in `00-hq/status/money-scout.sample.json`). Out: a read-only view, no writes back.
Two readers of the same file through `00-hq/design/ceo-room-ideas.js`: the CEO Room (dataset `money_scout` = the JSON uploaded as an artifact file; the card mounts at the top of the Work tab) and the private page `00-hq/design/idea-pipeline.html` (fetches `../status/money-scout.json`). The file holds internet text, so it is shown as text only and only http(s) addresses become links.
