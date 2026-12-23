# 🔔 TG/AP job alerts · world b3 add-on (A525)

**What it is:** a free Telegram channel that posts new Telangana and Andhra Pradesh government job notices the moment
the boards put them on their own sites, with the official link and, where one fits, a free Kalpa notes page.
Akhil asked for it on 22 Dec 2026 ("Build the bot") as a free way to bring exam students to the kits.

**Sources (official only):** TGPSC, APPSC and TGPRB recruitment pages, listed in `sources.json`. TGPRB's page is built by JavaScript, so the workflow reads it in headless Chromium (Playwright, pinned). No news, coaching
or job-aggregator site is ever read. A link is posted only if its host is the board's own.

**Three checks before any post:** official host · seen on two runs in a row · the link itself answers.
The first run only records what is already there, so old notices are never posted.

| File | What it holds |
|---|---|
| `alerts.py` | Fetch, find new official links, the three checks, the Telegram message, the phone preview |
| `sources.json` | Official pages, allowed hosts, which notes page fits which notice |
| `test_alerts.py` | 14 tests: look-alike hosts, http links, click-here titles, headings, seeding, seen twice, dead links, escaping |
| `state.json` | Written by live runs only: what was already seen or posted |
| `.github/workflows/job-alerts.yml` | Free schedule, 07:15-21:15 IST every 2 h (Oracle timer starts it; cron is the fallback) |

**Run:** `python3 03-kits/job-alerts/alerts.py --preview /tmp/preview.html` (dry run) ·
tests `python3 -m pytest -q 03-kits/job-alerts/test_alerts.py`.

**Going live (Akhil: one word):** alerts post to the existing public channel @Kalplabs, where the Kalpa bot is already an
admin, so no new channel or secret is needed. When Akhil says "go", commit the file `03-kits/job-alerts/LIVE` containing
`go` (the repo variable `JOBS_LIVE=go` also works). To move alerts to a separate channel later, set the secret
`TG_JOBS_CHANNEL_ID` (a `@name` or `-100…` id). Delete `LIVE` to stop.

**Why not Telegram Serverless (checked 22 Dec 2026):** it runs plain JavaScript with no npm packages and SQLite, and its
docs list no scheduled jobs, so it can't poll the boards on a timer. Durov called it free on 2 Dec 2026, but no limits are
published. It could later host a small `/start` reply or a Mini App for this channel.
