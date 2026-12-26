# Marketing weekly plan (from 26 Dec 2026)

Akhil, 25 Dec 2026: marketing must keep working on customers and promotion even when Claude's tokens run out, run by the
company brain on free models. Goal now: the first paid sale of Map Story and Chart Story (India, ₹299 each, ₹499 both,
kalpalabs.dpdns.org/map-story), then Tab Lifeboat installs worldwide. Books join from January.

Every claim comes from the product's facts sheet; `claims_check.py` fails a draft with open questions, "opens soon" for a live
product or a wrong price. Nothing goes public without Akhil's tap on the Telegram card. No mass messages, no fake accounts,
no fake reviews, never his personal accounts.

| Product | Buyer | Where they gather | What we say | Link that counts the visit |
|---|---|---|---|---|
| Map Story (₹299 skill, ₹499 made-for-you video) | Indian reel and YouTube explainer makers, exam teachers; paid Claude users for the skill | Kalpa Labs Telegram channel; r/claudeskills, r/ClaudeDesign, r/NewTubers (Feedback Friday), map-animation threads (launch/communities-map-chart.md) | Answer the "how do I make map animations" question fully first; mention Map Story once with "we made this"; the skill needs a paid Claude plan with code execution | kalpalabs.dpdns.org/map-story/?utm_source=<channel> (not counted yet: the page has no counter; Netlify visits not read) |
| Chart Story (₹299 skill; ₹499 with Map Story), ON HOLD until the fixed download is uploaded (PR 335) | Same makers, for chart and bar-race videos | r/canva bar-chart-race threads, r/claudeskills | Same help-first rule; no made-for-you chart video exists | same page |
| Tab Lifeboat (free) | Anyone who loses Chrome tabs | Kalpa Labs Telegram channel; tab-crash questions | Free, no account, snapshots every few minutes, data stays on the computer; never a Pro price | kalpalabs.dpdns.org/tab-lifeboat/?utm_source=<channel> (counted per source) |

## Daily loop (no Claude)
1. 06:00 and 18:00 IST, Oracle timer: `promo-autopilot plan` writes the next two days' posts and sends ONE Telegram card
   (approve or skip each post or a whole day, or ask for a new draft).
2. Every 30 minutes, 06:30-23:30 IST: `promo-autopilot cycle` reads his taps and posts approved items at their time.
3. Twice an hour: the free teams (`agents.yml`) run the marketing swarm (focus: Map Story, Chart Story, Tab Lifeboat) and the
   daily help-first reply drafts (`recurring.json`, key `helpfirst`). A used-up free model leaves the task `todo`; the next
   run picks it up (wait and resume, never dropped). Marketing keeps its own part of the free models' day (`quota_share.py`).
4. 21:30 IST: the scorecard sends the evening numbers: visits, installs, posts out, replies, checkouts, sales, with
   "not read" where a source can't be read. The brain's daily loop (`00-hq/brain/company.py`) reads the same queue and scorecard.

## Not running yet (each needs Akhil)
- Posting replies on Reddit or Discord: needs a Reddit app key for u/KalpaLabs (his account step). Until then reply drafts
  are written and kept in `00-hq/knowledge/`.
- A visit counter on the Map Story page: needs a site deploy (his go).
