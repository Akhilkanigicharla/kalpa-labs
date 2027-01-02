# Cards bot on Telegram Serverless (trial, 22 Dec 2026)

Akhil, 22 Dec 2026: *"Test it on the queue bot"*. This folder runs the approve-or-skip cards bot's tap handling on
Telegram Serverless, Telegram's own hosting for bot code. The trial uses a **separate test bot**; the live cards bot,
`promo-autopilot.yml` and the queue are unchanged until Akhil says to move.

## What changes
| | Today (getUpdates) | With Serverless |
|---|---|---|
| He taps Post / Skip | Nothing visible until the next GitHub run (every 30 min, 06:45–23:15 IST); overnight taps wait until morning | Answered at once ("Approved: it goes out at its time"), card marked at once |
| /pause, /resume, /status | Read at the next run | Saved at once, he gets a reply at once; applied at the next run |
| Where taps wait | Telegram keeps undelivered updates 24 h | Telegram Serverless `kv` store, 30 days |
| Planning, cards, posting | GitHub Actions + free models | Same, unchanged |
| Secrets in GitHub | MARKETING_BOT_TOKEN | MARKETING_BOT_TOKEN + TGCLOUD_TOKEN (CLI access token) |

Posting stays on GitHub Actions on purpose: it needs Python, Pillow, the free model keys and the git queue, and the
Serverless runtime has no npm packages, no filesystem and (as far as Telegram's pages say) no secrets store.

## How it fits together
- `tgcloud/handlers/callback_query.js`: his taps. Same `callback_data` as `autopilot.py` (`ap:y|n|r:<id>`, `ap:Y|N:<day>`,
  `ch:`, `ld:`). Only his user id counts. Saves the tap in `kv` (`tap:<update id>`, once per update), answers, marks the card.
- `tgcloud/handlers/message.js`: his commands in the private chat. `my_chat_member.js`: channel admin events (for the
  "use this channel?" question).
- `tgcloud/endpoints/pullTaps.js`: returns the saved taps and deletes the ones already applied. It refuses any caller but him.
- `autopilot.py`: when `TGCLOUD_TOKEN` is set, `poll` pulls the taps through the CLI's run API
  (`POST https://cloud.telegram.org/app<id>/manage/run`, from `@tgcloud/cli` 0.3.0's source) instead of `getUpdates`,
  applies them exactly as before, saves state, then clears them. Standard library only. Without `TGCLOUD_TOKEN`
  nothing changes.
- `tgcloud/endpoints/testCard.js`: trial only. The test bot sends two sample cards whose ids start with `test`, so a tap
  matches no real post.

## The trial (on a new test bot)
Akhil's steps, all in the Telegram app except step 4:
1. Open **@BotFather**, send `/newbot`, give it a name (for example "Kalpa Cards Test") and a username ending in `bot`.
   BotFather shows a bot token: it is not needed, don't send it anywhere.
2. In BotFather: **/mybots** → the test bot → **Serverless** → turn it on. If BotFather shows **Get access to Serverless**
   instead, tap it: access is still by invitation, so the trial waits for Telegram's yes.
3. Same place: **Serverless → CLI Access → Access token**, copy it.
4. Save it in GitHub as a repository secret named `TGCLOUD_TEST_TOKEN` (repo **Settings → Secrets and variables →
   Actions → New repository secret**). Never paste it in a chat.
5. Open the test bot in Telegram and tap **Start** once, so it may message him.

Then the agents run, in order (`trial-step.txt` on the trial branch, or the "Serverless queue bot trial" workflow):
`deploy` (pushes `tgcloud/` with CLI 0.3.0 and shows the webhook), `card` (two sample cards arrive), he taps a few
buttons (each answer should show within a second or two), `pull` (lists the saved taps and clears them).

## Facts and limits (checked 22 Dec 2026)
- Docs: https://core.telegram.org/bots/serverless and the docs shipped in `@tgcloud/cli` 0.3.0 (npm, 8 Dec 2026).
- Runtime: JavaScript in a V8 isolate; only the platform SDK (`db`, `kv`, `cache`, `api`, `fetch`, `tasks`) and project
  files; no npm packages, no timers; outbound `fetch` capped at 30 MB per response; `kv` values up to 64 KB, ttl up to 30 days.
- Scheduled tasks exist since CLI 0.3.0 (cron, UTC, at most one run at a time per bot).
- Outside services cannot push into a bot: there is no general inbound URL. Endpoints need Mini App init data. That is
  why `autopilot.py` pulls through the CLI's run API.
- **Price and free limits: not published.** Telegram's page states none. Durov called it free at its 2 Dec 2026 launch
  (as reported by bittime.com); a HackerNoon author paid nothing in early access and saw query limits (about 50,000 rows
  read, 10,000 rows per insert) on his account. Treat cost and quotas as unknown until Telegram publishes them.
- Access is by request in BotFather for now (HackerNoon, Oct 2026; bittime.com, Dec 2026).

## Tests
```bash
cd 00-hq/marketing/autopilot/serverless && node --import ./test/register.mjs --test ./test/test_handlers.mjs   # 12 offline tests
python3 00-hq/marketing/autopilot/test_autopilot.py   # includes the Serverless pull tests
```
