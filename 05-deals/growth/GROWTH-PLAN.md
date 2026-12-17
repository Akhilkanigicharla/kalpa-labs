# Telugu Deals growth plan to 12 Jan 2027 (13 Dec 2026)

Goal: Cuelinks first-month bonus. Realistic target: the ₹1,001-3,000 slab (+₹850). Stretch: ₹5,001-8,000 (+₹2,000).
Numbers and sources: `../research/growth-and-bonus-2026-12-13.md`. Only Cuelinks sales (boAt, Tata CLiQ, Amazon once
approved) count; EarnKaro Flipkart posts help subscribers, not the bonus.

## Rules (nothing here bends them)
- Organic and honest only: no bought members, no fake reviews, no fake discounts or urgency, no paid ads with
  Cuelinks links (Cuelinks/boAt ban it), no posting in other people's groups unless that group's own rules allow it.
- Akhil does not market or post himself (Akhil, 13 Dec 2026: "i wont market by meself"). The agents do all of it on
  Kalpa's own brand accounts; his only part in a public post is one Post/Skip tap on the card in his private Telegram chat.
- Every affiliate post starts with #ad. Share the channel link (t.me/Telugudeals2027), not raw affiliate links,
  on WhatsApp/Instagram/YouTube: affiliate links stay in the Telegram channel where each post carries the disclosure.

## The machine (built, PR on branch b5-deals-team)
- 5 slots a day in Telegram: 09:00, 12:30, 17:30, 20:00, 21:30 IST (matches the 9-11 AM, 1-2 PM, 6-10 PM windows
  the research found). Each slot: one deal or store offer, checked by the gates. Picker fills slots from the Cuelinks
  feed every pass; Akhil's hand-picked Flipkart deals (EarnKaro) take priority when present.
- Sunday 10:30 IST money tip (education, no links) keeps the channel useful between sales.

## Traffic plan (17 Dec 2026: rewritten, nothing here is Akhil's work)
| What | Who runs it | How |
|---|---|---|
| 3-5 deal posts a day in the Telegram channel | deals picker + poster (GitHub Actions, free) | `deals-picker.yml`, `deals-poster.yml`; links shown as a tap button with a store preview card |
| Channel description + pinned welcome post | poster bot (admin of the channel) | text in `telegram.md`; set once by the bot, no login for Akhil |
| Cross-posts to Kalpa's own brand accounts (Instagram, Facebook, Threads) | marketing autopilot | only the channel link, never raw affiliate links; each one waits for his Post tap |
| Telugu Shorts / Reels 3x a week | marketing autopilot (script + picture from `shorts.md`) | needs a Kalpa YouTube channel token; drafts only until then |
| tgstat.com listing, shout-out swaps | sales agent drafts the request | sent only after his tap, never from his personal accounts |
| "Today's deals" block on the Kalpa site | site, next deploy | links to the channel (`site-deals-page.md`) |

## Weekly check (Claude, Saturday)
- Cuelinks dashboard numbers are Akhil's to read (login); Claude reads clicks from the API reports endpoint
  (`/pub_api/v3/reports/performance`, needs the read:reports scope) once Akhil confirms the key has it.
- Keep what gets clicks: more of the store/category that sold, drop the slot that never gets views.
- 9-12 Jan: Republic Day teaser posts if stores announce sales (picker picks them up by itself).
