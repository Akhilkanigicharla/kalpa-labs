# Marketing autopilot: the agents promote, Akhil only taps

Akhil, 13 Dec 2026: *"i wont market by meself dont ask me to promote let marketing and sale team do the things and ask me what else we needed"*.

Before this, every marketing agent (Kavi, Sutra, Doot, Reel, Echo) wrote drafts that waited for Akhil to post them himself from
his own accounts (`../launch/2026-12-13/`). This folder replaces that with Kalpa's **own brand accounts**, posted by the agents
through each platform's official free API. Akhil's only job is one tap per post (or one "Approve all" per day) in his private
Telegram chat with @Kalplabsbot. His personal accounts are never used.

## How a post happens
| Step | When (IST) | Who | What |
|---|---|---|---|
| Plan | 06:00 and 18:00 | Kavi + Lens (free models, `../pipeline.py` rubric) | Writes the next 2 days' posts from `calendar.json`, only for channels that are set up. A draft that fails the checks is rewritten twice, then dropped; Akhil never sees it. |
| Ask | right after | Telegram bot | One card per post in Akhil's private chat: **✅ Post / ⏭ Skip / 🔁 New draft**, plus **✅ Approve all** for each day. |
| Read taps | every 30 min, 06:45–23:15 | autopilot | Only Akhil's own Telegram user id counts. `/pause`, `/resume`, `/status` work in the same chat. |
| Publish | same run, at the post's time | autopilot | Approved posts go out at their slot. More than 12 h late = expired, never posted stale. One channel failing never blocks the others. |
| Sign-ups | same run | sales | Each new website sign-up becomes a card with the WhatsApp reply; it is sent only after **✅ Send reply**. |
| Tokens | Monday 09:30 | autopilot | Refreshes the 60-day Instagram and Threads tokens and saves them back (needs `GH_SECRETS_TOKEN`). |

GitHub Actions cron can run late or skip a slot, so a post can go out later than its time (never more than 12 h).

## What may be posted
- **Products only after they pass the production-grade check.** `products.json` lists each product with `grade`. Only the
  production-grade check sets `pass`, with `evidence` and `checked_at`; a pass older than 30 days stops counting. After the 18 Dec 2026
  check only the free study tracker passes; the other six are `fail`, each with its blocker in `evidence`.
- **Until then, helpful tips only**: study methods, tab and QR habits, AI cost basics. No product name, no offer, no price,
  no date, no number, no user count, no rank or result. A fact may appear only after it is in `facts.json` with its sources.
  The fact guard (`lint()` in `autopilot.py`) blocks rupee amounts, percentages, years, dates and counts it can't match.
- Brand rules from `../skills/brand-voice.md` and `01-botbhai/botbhai/social/compliance.py` (ASCI, CCPA coaching rules).
- Never: b7 trading (SEBI), b5 Telugu Deals (has its own poster and growth team), Akhil's personal accounts, WhatsApp groups.

## Channels (facts checked 13 Dec 2026; full notes and links in `research/`)
| Channel | Automatic? | Why / limit |
|---|---|---|
| Telegram channel @Kalplabs | ✅ free | @Kalplabsbot posts as admin. It has a webhook (409 on 13 Dec), so the Post/Skip cards come from a second bot (MARKETING_BOT_TOKEN) whose taps are read with getUpdates (kept 24 h). |
| Instagram (Business or Creator) | ✅ free | Instagram API with Instagram Login: no Facebook Page needed, no App Review for our own account. Picture must be a JPEG at a public address (the repo's raw link). Meta's pages give 50 and 100 posts a day; we cap at 25. Token 60 days, refreshed weekly. |
| Facebook Page | ✅ free | Page token does not expire. The Meta app must be switched to Live, or posts are seen only by app testers. |
| Threads | ✅ free | Tester role on our app, 250 posts a day, 500 characters. Token 60 days, refreshed weekly. |
| Bluesky | ✅ free | App password. 300 characters. Small Indian audience; cheap to keep. |
| Mastodon | ✅ free (A529) | Token with write:statuses from the account's own Settings; no review. 500 characters on mastodon.social. |
| Discord server | ✅ free (A529) | Webhook on the brand server's announcements channel; 2,000 characters; mentions off. |
| YouTube Shorts (@KalpaLabs) | ✅ free, later | 100 uploads a day, public allowed for unverified projects since 2 Nov 2026 (Google's revision history and quota page, both read 13 Dec). Needs a video file: no automatic video slot yet. |
| LinkedIn company page | ❌ for now | Community Management API approval needed (registered organisations only, weeks of review, may be refused). |
| X | ❌ | No free tier since Feb 2026: $0.015 per post, $0.20 with a link, prepaid credits and a card (re-checked 22 Dec 2026). |
| TikTok | ❌ | Until TikTok's audit, posts stay private; the audit doesn't accept tools that post only to your own accounts. |
| WhatsApp Channel | ❌ | No official API to post to a Channel. |
| Google Business Profile | ❌ | Online-only businesses are not eligible. |
| Pinterest | later | Pins stay private until a Standard-access review with a recorded demo. |
| Reddit, Quora, ShareChat, Moj | ❌ | No posting API (Quora, ShareChat, Moj); Reddit needs approval and treats promotion bots as spam. |
| Email newsletter | later | Brevo free (300 a day) rewrites a gmail.com sender to brevosend.com; needs our own domain's email first. |

## One approved post, every channel (A529, 22 Dec 2026)
Akhil's one tap (or "Approve all") sends the same post to every brand channel that has its key. Long channels (Telegram,
Facebook, Instagram, Discord) get the whole post; short ones (Bluesky 300, Threads 500, Mastodon 500) get a cut made by
`formats.py`: whole lines and whole sentences from the end are dropped, the hook and the link stay, no word is added, and the
cut is shown on the approval card. A channel no clean cut fits is left out of that post. Why we didn't install Postiz or
another open-source scheduler instead: `research/one-click-poster-2026-12-22.md`.

## Sales follow-up (website sign-ups)
The sign-up form (`00-hq/site/index.html`) asks for a WhatsApp number and a consent tick ("Kalpa Labs may contact me on WhatsApp
about this request"); it has no email field. So the reply goes on WhatsApp, as a Meta-approved template (`REPLY` in
`autopilot.py`), only after Akhil's tap, only to numbers whose owner ticked consent. Lead details never enter git: the state
file keeps a hash and Netlify's random submission id. Until the WhatsApp Business number exists, each sign-up still reaches
Akhil as a card so nothing is lost, marked "can't send yet". Business-started WhatsApp messages are paid per message
(India marketing rate ≈ ₹0.86 from 1 Jan 2026 per two third-party sources; Meta's own rate card was not readable, so unverified).

## Run it
```bash
python3 00-hq/marketing/autopilot/autopilot.py status          # channels, product gate, queue counts
python3 00-hq/marketing/autopilot/autopilot.py plan --offline  # drafts with a sample text, no model calls
python3 00-hq/marketing/autopilot/test_autopilot.py            # 61 offline tests (also in BotBhai test-all.sh)
python3 00-hq/marketing/autopilot/test_formats.py              # per-channel cuts, 10 offline tests
```
Workflow: `.github/workflows/promo-autopilot.yml` ("Marketing autopilot"; Run workflow → action `status`, `plan`, `cycle`, `refresh`).
One-time setup that only Akhil can do: `SETUP.md`.
