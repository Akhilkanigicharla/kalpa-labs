# Telegram Serverless, Oracle free tier reel and Ruflo reel (22 Dec 2026, A526)

Akhil, 22 Dec 2026 14:41 IST: "telegram has serverless option where you can host apps check latest updates ... use all these
things where you can enhance company with free resources", plus two Facebook reels (Theautomationguy: Oracle Cloud free
server; Kayvon Jafarzadeh: Ruflo swarm). Each reel was opened logged out in the cloud browser and its caption read in full.

## 1. Telegram Serverless: real, with limits not yet published
| Check | Finding | Source (read 22 Dec 2026) |
|---|---|---|
| Official docs | "Telegram Serverless" runs bot and Mini App backend code on Telegram's servers. Each call runs in a V8 isolate; code is **plain JavaScript ES modules only, with no npm packages** (only its own SDK). Each bot gets a SQLite database. Network access only through the SDK's `fetch` (responses capped at 30 MB). Mini App front ends are served at `app<app_id>.tgcloud.ai`. Turn it on in @BotFather → Serverless, then `npm create @tgcloud/bot`, `npx tgcloud push` / `migrate`. The docs mention no scheduled jobs | core.telegram.org/bots/serverless (page copy of 26 Oct 2026; its "Recent changes" list a 6 Oct 2026 update, CLI 0.2.0) |
| Free? | Pavel Durov presented it as "a free Serverless cloud" at Blockchain Life 2026, Dubai, on 2 Dec 2026. Launch date and quotas weren't announced | ForkLog; Bittime (3 Dec); Teletop (4 Dec); build-mini.app guide |
| Bot API changelog | Bot API 9.4-10.5 (Feb-Nov 2026) list no hosting feature; Serverless has its own docs page | core.telegram.org/bots/api-changelog |

**What fits Kalpa:** nothing runs there today. The job-alert bot (A525) has to read the boards' pages on a timer, and Serverless
lists no timer, so the bot stays on free GitHub Actions and posts through the plain Bot API. Later, Serverless could host a small
`/start` reply or a Mini App for the job-alert channel, or BotBhai demo bots, if the free quota turns out real. That needs
Akhil to switch it on in @BotFather (his account) and a CLI token secret.

## 2. Reel: "Oracle Cloud FREE server, 12 GB RAM, 200 GB, 10 TB, 2 databases"
The caption claims an Always Free ARM server with up to 12 GB RAM, 200 GB storage, 10 TB monthly outbound transfer, 2 free
databases and $300 of trial credit for 30 days. This matches what Kalpa already uses: two Oracle servers (gold bot; n8n +
timers). The repo notes say the Ampere A1 allowance was halved to 2 OCPU / 12 GB on 15 Jun 2026 (`00-hq/oracle-coder/README.md`,
`00-hq/always-on/README.md`). Oracle's free page (copy of 21 Dec 2026) lists the services and the $300/30-day credit, and says
accounts idle for 30+ days may be suspended. **Nothing new to add.** The "comment FREE for my guide" is a lead magnet with no
repo or tool.

## 3. Reel: "Ruflo, queen agents run a 60+ agent swarm inside Claude"
- Repo `ruvnet/ruflo` (formerly claude-flow): **MIT**, about 84.6k stars, 9.9k forks (page copy of 17 Dec 2026). It installs
  Claude Code plugins, or through `npx ruflo init` adds `.claude/`, hooks, an MCP server and a background daemon; installer `curl | bash`.
- The reel's "stretch your Claude usage by up to 250%" claim does not appear on the repo page, and there is no cost study.
  A write-up by Augment Code (a competing vendor, 18 Jun 2026) found no benchmarks and called it "a moving target".
- **Not adopted.** It runs inside Claude Code and spends Claude usage, but Akhil's rule is that the worlds run on n8n,
  OpenRouter and free models, not Claude (18 Dec 2026). Kalpa already has its own free-model swarm and a model router
  (`00-hq/llm-router`, `00-hq/agents`). Its one useful idea, "send small tasks to a cheaper model", is already how the router works.

## Sources
- https://core.telegram.org/bots/serverless · https://core.telegram.org/bots/api-changelog
- https://forklog.com/en/news/telegram-unveils-major-updates-for-messenger · https://www.bittime.com/en/blog/telegram-serverless-pavel-durov-hosting-bot · https://teletop.org/en/blog/telegram-serverless-free-bot-mini-app-hosting · https://build-mini.app/en/guides/telegram-update-december-2026
- https://www.oracle.com/cloud/free/
- https://github.com/ruvnet/ruflo · https://www.augmentcode.com/learn/ruflo-claude-code-multi-agent-orchestration
