# Salon booking bot: research behind the 23 Dec 2026 hardening

Why BotBhai narrows to one job (WhatsApp booking for salons, done for you) and what each finding changed in the code.
Sources come from `papers-2026-12-23.md` and `product-audit-2026-12-23.md` (opened on 23 Dec 2026 by the research
thread), plus the checks listed under "Checked in this run". Anything not re-checked here is marked "from the audit".

## 1. Findings → changes

| Source | Finding | What changed in BotBhai |
|---|---|---|
| Guy et al. 2012, meta-analysis of SMS reminders (PMC3419880) | Reminders raise attendance; pooled OR 1.48 | Two reminders per booking (`setups/salon/templates.json` `day_before`, `two_hours`) |
| BMJ Open 2016, e012116 | Several reminders do better than one (~25% vs ~6% improvement); 24/48/72 h timing made little difference | Day before + 2–3 h before, both with Confirm / Reschedule / Cancel buttons (`core/reminderflow.js`) |
| Werner et al., BMC Health Services Research 2023 | Telling people what a missed slot costs others, in their own language, helps | Copy says the slot is **held for them** and that cancelling lets someone else have it; 5 language versions (English, Telugu, Hindi, Tenglish, Hinglish) |
| Kuanr et al. (EJM); Haupt et al. 2023; CMR 2026 | Bot failures push customers away; a human who is hard to reach is the top complaint | `core/guard.js`: "insaan", "manishi", "owner", "call me"… go to a person **before** the engine or any model; second miss in a row hands over; the owner gets the last 10 lines of the chat |
| Haptik, arXiv 1812.02914; Kusampudi et al., RANLP 2021 | Code-mixed intent detection reaches ~95–97 F1; normalising Telugu-English spellings adds ~2.5 points | `core/spelling.js` normalises Romanised Telugu/Hindi before intent matching; on our 42 fixture messages the engine goes from 34/42 to 42/42 (`core/spelling.test.js`) |
| Sharma et al., IEEE TEM (292 SMEs) | Complexity is the biggest blocker for small businesses | Sell "set up for you, fewer no-shows", not a toolkit; no new screens for the owner, only one reminder line in the report |

## 2. Market and platform facts

| Fact | Source | Consequence |
|---|---|---|
| WhatsApp's Business Solution terms bar general-purpose AI chatbots from 15 Jan 2026; bots that serve a business's own customers (support, booking) stay allowed | Checked in this run: TechCrunch, 18 Oct 2025; Business Standard, 22 Oct 2025 | BotBhai stays a task bot: rules first, the free model only picks an intent from a fixed list (`core/fallback.js`), never chats freely |
| Unofficial WhatsApp clients (Baileys, Evolution API in Baileys mode) risk permanent number bans | from the audit | Only the official WhatsApp Cloud API; the webhook door (`webhook-door/worker.js`) verifies Meta's HMAC signature |
| Fresha (about 140K businesses) sells an AI Concierge add-on at $29.95 per location per month; Booksy is free for 500 providers | from the audit | We can't win on price against bundled suites; we win on Telugu/Hindi/Tenglish/Hinglish chat, done-for-you setup and fewer no-shows |
| Solo "AI receptionist" products listed on TrustMRR show $49 and $0 MRR | from the audit | Don't sell a generic AI receptionist; sell the booking result |
| Chatwoot is MIT outside its `enterprise/` folder; Cal.diy is MIT since 15 Apr 2026; Typebot is FSL (no competing products) | from the audit | Our slot maths already ports Cal.com/Cal.diy (MIT) rules (`core/slots.js`); Typebot must not be copied |
| Cloudflare Queues on the Workers Free plan: 10,000 operations a day (about 3,300 messages), 24 h retention, up to 100 retries | Checked in this run: developers.cloudflare.com/queues/platform/pricing and /limits | Optional fast-ack mode in the webhook door: Meta gets 200 at once, a queue consumer forwards with backoff |

## 3. What was built (all in `01-botbhai/botbhai/`)

- `webhook-door/worker.js`: message-id idempotency, optional Queue mode (200 at once, retries with backoff, dead-letter queue), Meta signature passed on for a second check.
- `core/slots.js` + `core/tz.js`: prep/clean-up buffers per service; any IANA time zone with daylight saving (`time_zone` in the client config, IST by default); `core/engine.js` reads "today/tomorrow" in that zone.
- `supabase/schema.sql`: `book_interval()` locks real minutes (service + buffers) per salon-day, checks the peak against chairs and keeps one stylist from two bookings at once; `consents` (opt-in/STOP with the exact words shown); `reminder_log` (sent → delivered → read, and what the customer did).
- `core/guard.js`, `core/spelling.js`, `core/functions/salonturn.js`: safety net before the engine and any model; 2-miss hand-over with transcript; spelling; opt-in notice; reminder taps (stale taps change nothing); freed-slot note to the owner.
- `core/reminderflow.js`, `setups/salon/templates.json`, `tools/create-templates.js`: Confirm / Reschedule / Cancel quick replies with booking refs, 5 language versions.
- Owner view: `core/functions/leads.js` returns reminder results; the dashboard report shows them next to no-shows.

## 4. Gaps and open questions

- No peer-reviewed study of Indian salon WhatsApp bots exists (papers file, "Gaps"); the fixture set is our own writing, not real customer data. Replace it with anonymised real messages once there are customers.
- Tenglish/Hinglish reminder templates are filed under language code `en`. Meta may reject Latin-letter Telugu/Hindi under English; if it does, those customers get the English template.
- `consents` rows are kept as proof of opt-in/STOP and are not deleted by "erase on request"; `reminder_log` is not yet in the daily clean-up because the privacy page would have to list it. Both need the legal read before going live.
- The 2–3 h reminder relies on an hourly scheduled run; GitHub/Netlify crons can run late, so it can land 1–3 h before.

## 5. Needs Akhil (nothing here is done for him)

1. Meta business verification and a WhatsApp Business number for the demo salon (Cloud API, not the Business app).
2. Submitting the reminder templates for approval (`node tools/create-templates.js salon <WABA_ID>` with his token), then waiting for Meta.
3. Deploying the webhook door to Cloudflare and setting its secrets; creating the two queues only if he wants fast-ack mode.
4. Running the new `schema.sql` in Supabase (adds three columns, one function, two tables; safe to re-run).
5. A legal read of the opt-in wording, consent retention and the privacy-page line for reminder results.
