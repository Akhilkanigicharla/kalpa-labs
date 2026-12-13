# Telugu Deals growth plan to 12 Jan 2027 (13 Dec 2026)

Goal: Cuelinks first-month bonus. Realistic target: the ₹1,001-3,000 slab (+₹850). Stretch: ₹5,001-8,000 (+₹2,000).
Numbers and sources: `../research/growth-and-bonus-2026-12-13.md`. Only Cuelinks sales (boAt, Tata CLiQ, Amazon once
approved) count; EarnKaro Flipkart posts help subscribers, not the bonus.

## Rules (nothing here bends them)
- Organic and honest only: no bought members, no fake reviews, no fake discounts or urgency, no paid ads with
  Cuelinks links (Cuelinks/boAt ban it), no posting in other people's groups unless that group's own rules allow it.
- Every post outside Akhil's own Telegram channel is a public post: Claude drafts, **Akhil posts** after his yes.
- Every affiliate post starts with #ad. Share the channel link (t.me/Telugudeals2027), not raw affiliate links,
  on WhatsApp/Instagram/YouTube: affiliate links stay in the Telegram channel where each post carries the disclosure.

## The machine (built, PR on branch b5-deals-team)
- 5 slots a day in Telegram: 09:00, 12:30, 17:30, 20:00, 21:30 IST (matches the 9-11 AM, 1-2 PM, 6-10 PM windows
  the research found). Each slot: one deal or store offer, checked by the gates. Picker fills slots from the Cuelinks
  feed every pass; Akhil's hand-picked Flipkart deals (EarnKaro) take priority when present.
- Sunday 10:30 IST money tip (education, no links) keeps the channel useful between sales.

## Traffic plan, 10 minutes a day for Akhil (all drafts in this folder)
| Day part | Akhil does (phone) | Draft |
|---|---|---|
| Morning, once | Post 1 WhatsApp Status from the day's best offer (screenshot of the Telegram post + channel link) | `whatsapp.md` |
| Once, now | Make a WhatsApp Channel "Telugu Deals" and post the welcome text; then forward 1 offer a day | `whatsapp.md` |
| Once, now | Telegram channel description + pinned welcome post | `telegram.md` |
| 3x a week | One 20-30 s Telugu Short/Reel from `shorts.md` (screen-record the offer page, Telugu voice or text) | `shorts.md` |
| Once, now | Instagram bio line + first 3 captions | `instagram.md` |
| Once, now | List the channel on tgstat.com (free listing; check its rules first) | `telegram.md` |
| Once | Ask 2-3 small Telugu tech/shopping channels for a shout-out swap (their rules, their yes) | `outreach.md` |
| After the site deploy | A "Today's deals" section on the Kalpa site linking to the channel | `site-deals-page.md` |

## Weekly check (Claude, Saturday)
- Cuelinks dashboard numbers are Akhil's to read (login); Claude reads clicks from the API reports endpoint
  (`/pub_api/v3/reports/performance`, needs the read:reports scope) once Akhil confirms the key has it.
- Keep what gets clicks: more of the store/category that sold, drop the slot that never gets views.
- 9-12 Jan: Republic Day teaser posts if stores announce sales (picker picks them up by itself).
