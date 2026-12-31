# Sales desk: Sellbird's idea, rebuilt on free models (23 Dec 2026)

Akhil, 23 Dec 2026: *"use this concept Sellbird and enhance our marketing team or sales team"*.

Sellbird (ethanplusai/sellbird, AGPL-3.0, about 12,300 stars) finds businesses, reads their websites, writes cold email
and sends it. It runs on a paid Claude or ChatGPT plan, so we copy none of its code and none of its sending. This desk
keeps the useful parts and adds Kalpa's limits.

## How a deal moves
| Step | Who | What |
|---|---|---|
| 1. Find | Kalpa Leads (`00-hq/leads`, already built) | Organisations from OpenStreetMap or seed lists, read on their **own** websites, scored per world. 7-day download, locked with `SALES_KEY` (this repo is public, so its downloads are too). |
| 2. Keep only who we may write to | `rules.py`, code only | Opt-in people and partners anywhere. Otherwise only a role mailbox (info@, hello@ ...) on the organisation's own domain, in India or the US (US needs a business postal address). When signs of the country disagree the strictest wins; no sign means opt-in only. Never EU/UK cold, never webmail or a person's address cold, never anyone who said stop; a stop covers the whole organisation. |
| 3. Score and pick | `desk.py` | Kalpa Leads' score plus role mailbox, site facts and opt-in bonuses; at most 5 a day, one per domain, skipped deals rest 90 days. |
| 4. Only real offers | `desk.py` | A world is pitched only while its product passes the production-grade check (`products.json`, pass under 30 days old). Today that is the free study tracker for coaching institutes (b3). |
| 5. Write one personal email | free models (Groq, OpenRouter free, Gemini) via `00-hq/agents/runner.py` | Uses one fact from their own site; no numbers, prices or result claims. A plain template, which claims nothing about them, if no model answers. The prompt never contains the email address. |
| 6. Check in code | `rules.lint` | Spam words, fake "Re:", placeholders, invented numbers, shouting, too long, any link the model wrote, and a look-alike check against the last 30 days (no bulk mail). |
| 7. Akhil's card | Telegram, his private chat | Full text and address. **Open in Gmail** fills the email in his own Gmail; he presses Send. Then **I sent it** or **Skip**. |
| 8. One follow-up | after 4 working days with no reply | A short check-in card (never a fake "Re:"), then **They replied** / **Stop**. Never a third email; closed 7 days later. |
| 9. Count | daily | Telegram line and `00-hq/status/sales-desk.json` (counts only). The pipeline itself is an encrypted 90-day download (`box.sh`). If it is missing, or the key changed, the desk stops and says so: it never starts from zero and writes to people twice. |

Taps come back through the marketing autopilot (it reads every tap on the cards bot; `sd:` buttons go to `taps.py`, which
saves only a hashed id, the action and the time).

## Law it follows (checked 23 Dec 2026)
- **US, CAN-SPAM** (FTC compliance guide): applies to business email too; true sender and subject, say it is an
  advertisement, a valid postal address (a USPS PO box or registered private mailbox is fine), an opt-out honoured within
  10 business days and working 30 days, up to $53,088 per bad email. US mail is blocked until `SALES_POSTAL` is set.
- **UK, PECR + UK GDPR** (ICO B2B page): companies need no consent, but sole traders and some partnerships do, and a named
  work address falls under UK GDPR. We can't tell them apart from a website, so UK and EU get opt-in or partners only.
- **India, DPDP Act**: role mailboxes of organisations only, no personal data in prompts or git; opt-outs kept as hashes made with the secret key.
- Every email: real sender name and email, Kalpa Labs' site, and "reply 'no thanks' and I won't write again".

## Turn it on (needs Akhil's yes)
1. Secrets `SALES_FROM_NAME` and `SALES_FROM_EMAIL` (the real sender shown in every email); optional `SALES_GMAIL_ACCOUNT`
   (which of his Gmail accounts the button opens); `SALES_POSTAL` only for US organisations, never his home address.
2. Secret `SALES_KEY`: 24 or more random characters. Keep a copy; without it the opt-out list and the pipeline can't be read.
3. Repo variable `SALES_DESK` = `on`. Then run **Kalpa Leads** for world b3 so the desk has a fresh list.
4. When someone replies, tap **They replied** or **Stop** on their card. Both buttons stay on it after **I sent it**, so a
   "no thanks" is honoured the same day and no follow-up card comes.

Tests: `python3 00-hq/sales/desk/test_desk.py` (offline, no model, no network).

## BotBhai demo card (A632, 31 Dec 2026)
Akhil, 28 Dec 2026, on the "sell it in one call" reel: *"So this for botbhai"*. `demo_prep.py` turns one Kalpa Leads row
(a shop's public listing) into the card for a BotBhai demo, in the order that sells: the owner's own missed-booking
sum, the demo, three plain answers, prices beside their own number, the free 14-day pilot.

- Code only: no model, no network, nothing sent, nothing saved. `python3 00-hq/sales/desk/demo_prep.py lead.json`
- What the listing does not say (prices, hours, staff) is listed under "ask the owner". It is never guessed.
- The demo itself runs as BotBhai's sample shop; the card says so. A listing fills only the name and address.
- Prices come from `01-botbhai/docs/sales/prices.json`. The card also lists what must not be promised yet.
- Not part of the daily run: the desk pitches BotBhai only after it passes the production-grade check.

Tests: `python3 00-hq/sales/desk/test_demo_prep.py`.

Reviewed 24 Dec 2026 by the review loop (`00-hq/crew`, A621): the problems found and what was done are in the pull request.
