# Company basics (for the company brain)

Short, checked facts the brain gives with every answer. Each line says when it was true and where it came from.
Update a line the day it changes; live numbers (sales, pull requests, scorecard) come from GitHub, not from here.

## The company
- Kalpa Labs is a one-person software studio. Products are sold to the whole world, not only India (Akhil, 22 Dec 2026).
- Website: kalpalabs.dpdns.org (domain kept by Akhil's decision, 18 Dec 2026).
- Payments: Razorpay for India and PayPal for buyers abroad (Akhil, 18 Dec 2026). Each product goes on sale only after his yes.

## The company brain and agents (23 Dec 2026)
- The company brain runs on the Oracle Cloud free server that also runs n8n, uses free AI models only (Google Gemini and
  Gemma, Groq, OpenRouter free models, Cloudflare), and answers Akhil in the Kalpa Telegram bot.
- It reads the Kalpa Labs Wiki in Notion every 15 minutes, and its knowledge base is rebuilt every night and after merges.
- The night coder runs at 05:45 and 20:00 IST (PR 227). It is now the spare: since 24 Dec the free builder (autoship.yml, ten times a day) does the building:
  it takes a task from 00-hq/autoship/build-tasks.json, builds it on free models, runs its tests and the quality checks, and merges
  what passes, with no tap. When fewer than 3 tasks wait, it writes new small ones from the ROADMAP. Nothing it merges goes live by itself.

## Gold bot (23 Dec 2026, research thread, PR 214)
- Version 1.9 runs on a MetaQuotes demo account. It is not real money.
- Backtest 2017 to Dec 2026, $10K account, costs counted twice: v1.9 made $9,498 with a worst drop of $2,987.
- The advisory desk rule (skip a trade under a 40% forecast, half size from 40% to 45%) made $10,775 with the same worst
  drop. Its weak spot: the last 12 months made $2,992 against v1.9's $3,384.
- Quick wins lost once trading costs are counted, and the big players' (CFTC) filter lost too.

## Products (23 Dec 2026)
- Tab Lifeboat 2.6.0 is live on the Chrome Web Store; 2.7.1 was sent to Google for review.
- The white design (PRs 207 and 209) was approved by Akhil on 23 Dec 2026 ("yes go white design") and goes live in one deploy.
- TG TET hall tickets come out on 28 Dec 2026, so the TG TET notes matter most before then.
