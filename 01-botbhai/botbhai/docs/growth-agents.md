# Growth agents for clients (A155)

Code: `core/growth.js` (pure, no network) · tests: `node core/growth.test.js` (22 checks, in `tools/test-all.sh`).

Two agents for gyms, salons and real estate. Both reuse what BotBhai already has: Meta lead parsing (`automations.parseMetaLead`), review + referral timing for completed visits only (`automations.dueReminders`, M10), the shared inbox (`functions/inbox.js`) and WhatsApp post approval (`social/approve.py`).

## 1. New-customer agent
| Step | When | Rule |
|---|---|---|
| Instant hello | lead ≤ 1 h old | only once; a lead older than 1 h that was never greeted gets nothing (no surprise message days later) |
| Day 1 nudge | 24–48 h | stops the moment the lead replies, books or says STOP |
| Day 3 last note | 72–96 h | then silence for ever (unless they write) |
| Review ask | 20–30 h after a visit the owner marked done | `dueReminders`; no reward, no "if you liked us" filter (Google review policy) |
| Referral | 3 days after a done visit | marketing: needs a marketing opt-in, max 2 marketing messages a month |

## 2. Social media agent
Drafts come from the existing Social Team (`social/`). `approvePost` only accepts `owner:` or `staff:` approvers, never an agent. It stores a fingerprint of the caption + media; any edit after the OK blocks publishing until a fresh OK. Held automatically: empty or > 2,200-character captions, real-estate posts without a RERA registration number (RERA Act 2016 s.11(2), checked 8 Dec 2026 on rera.ap.gov.in advertisement guidelines + LiveLaw report on WB RERA), gym posts with weight-loss guarantees or "cure" claims (ASCI).

## 3. Consent gate (`canMessage`)
Every outbound growth message passes this first. Order: STOP → recorded WhatsApp consent (source + time, e.g. the Meta lead form checkbox or a booking) → marketing opt-in + 2 a month for referral/win-back/offers → polite hours 10:00–20:00 IST (our own rule, not a legal limit; a customer who wrote in the last 30 min can be answered) → `session` text inside 24 h of their last message, otherwise an approved `template`.

## 4. Owner growth inbox
Ideas from Chatwoot (MIT core; ideas only, no code): one queue, newest first, with counts the owner sees at a glance: posts to approve, hot new leads, messages the gate held (and why).

## Goldfish review (fresh read, 8 Dec 2026)
1. "Instant hello to old leads would surprise people" → fixed: 1 h limit.
2. "A review ask with a discount breaks Google rules" → test forbids reward words in all 5 languages.
3. "Edits after approval could slip through" → fingerprint check.
4. "Quiet hours could block replying to a customer who just wrote" → 30-min exception.
5. Open: wiring into `functions/reminders.js` + `metaleads.js` and an owner-inbox screen (A131 logins come first); TRAI DLT rules cover SMS/calls, not WhatsApp, so we send no SMS here.
