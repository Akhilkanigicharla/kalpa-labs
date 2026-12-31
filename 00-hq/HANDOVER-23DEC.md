# Kalpa Labs handover, 23 Dec 2026 (8 PM IST, updated 9 PM IST)

Akhil, 23 Dec 2026: "update everything to brain if it's out of token kind of thing in detail line by line".
This page is for the company brain and for any session that picks the work up with no memory of today. It lists every open
workstream with its state, the next step and who owns it, then Akhil's standing rules, the standards, and how to run each
server and workflow. No secrets are written here: keys live only in GitHub, Netlify and the servers' root-only files.

Owner words used below: **Akhil** = only he can do it (sign-ins, money, legal, public posts, real-money trading);
**Claude** = a Claude session builds it; **brain** = the company brain on Oracle may do it on its own (safe jobs only, and a
merge or deploy only after Akhil taps Yes on that exact card in the Kalpa bot); **agents** = the free-model agent team.

Older handovers: `00-hq/HANDOVER-19DEC.md` (19 Dec), `00-hq/HANDOFF.md` (6 Nov). This page wins where they differ.

## 00. Latest, 23 Dec 9 PM IST (Akhil's Claude usage ran out here; this section wins over everything below)

Akhil, 9:01 PM: "Tokens are about to complete update everything to brain and notion and GitHub". When a Claude session
comes back, Akhil says "read the 23 Dec handover" and the session starts from this page.

### Decisions Akhil made tonight (8:30 to 9 PM IST)
- **Gold bot, real money:** Akhil plans to start real money on 31 Dec (his call on the day, his yes needed). He is thinking
  of ₹10,000 and asked for R&D on a funded (prop firm) account running our bot versus his own small account.
  - Fact found: at the smallest lot (0.01) the bot's best setups risk about $40 (VP H1) to $56 (Donchian H4) a trade, so on an
    account below about $9,000 the size check skips them. ₹10,000 (about $115) is too small for the bot as built today.
  - Investigation result: the $240 demo loss is real but v2.0 placed none of those trades. The old November bot lost $177
    (74%). Since 10 Dec versions 1.4 to 2.0 are down about $36 over 17 trades. 23 Dec cause: v1.9 Pullback M5 kept selling
    while gold rose; four sells stopped out within minutes. Demo NOT switched back (nothing to gain).
  - Being built (v2.1 real-money guards, demo from 24 Dec): a setup switches off for the day after 2 losses, 1% daily stop,
    pause plus Telegram alert at 5% total down, 0.25% risk per trade. 10-year replay on $10,000: about $18 a week after
    costs, worst year about $2,200 down. Two weeks of demo cannot prove live profit; Claude's advice: no real money until a
    version shows forward demo profit over several weeks, and only money he can lose.
  - R&D running (gold investigation thread): prop firm fees, pass rates, their rules on bots/EAs, what Indian law (RBI,
    LRS, overseas forex) allows, and MCX gold through an Indian broker as the alternative. Output: one recommendation with
    real cost and worst case. Owner: Claude thread, then Akhil decides.
  - Still needed from Akhil: real account size and broker (the preset's size check needs them).
- **Ledger Peaks:** ₹4,999 approved ("ledger peaks ok"), price kept after its rebuild.
- **Five products go back for a full rebuild:** Map Story, Chart Story, Ledger Peaks, agent template, PinVeil. Akhil: they
  were built without the 400 engineering standards, real-time integrations and UI detailing needed to sell. Each is rebuilt
  to every standard and is not promoted until it passes. Owner: production-grade thread. Open question to Akhil: keep selling
  them while rebuilt, or make them free for now (audit suggested free).
- **Product audit order (PR 246, draft):** 0 paid sales so far (only the ₹199 self-test, refunded); Tab Lifeboat has 5 store
  users. Rebuild order: 1 Kalpa QR Pro (PR 249), 2 Tab Lifeboat Pro 2.8.0 (PR 248), 3 Photo Studio (PR 250),
  4 exam study app (PR 251), 5 BotBhai salon booking (PR 252). All drafts, none live.
- **Amazon earning task ("do all of them"):** KDP books from the exam kits and other products (KDP ID verified 23 Dec 6:09 PM),
  Associates store id kalpalabs21-21 (worldwide, other country stores too), Amazon Influencer storefront, Merch on Demand,
  audiobooks for Audible, selling Kalpa products on Amazon abroad. Research ranks each route by real earnings data and
  whether it is open from India. Nothing is published and no new Amazon program is signed up without Akhil's yes.
  Owner: Amazon task thread.
- **SearchMyAIChats ("do both"):** official export files stay the default; account sync is an opt-in extra the person
  switches on. Before sync ships: legal team checks each AI site's terms and Google's store rules, users see a plain
  warning, and sync can be turned off per site. Search by meaning still being tested in real Chrome; nothing goes to the
  store yet. PR 247 (rebuild), PR 216, PR 204 ($9.99 lifetime abroad) open. Owner: SearchMyAIChats thread.
- **Tab Lifeboat privacy page:** merged (PR 242), live with the midnight deploy; then paste its link in the Chrome Web Store.
- **Sales desk:** Akhil said "Merge both" (with the privacy page). PR 243 was still open as a draft at 9 PM; its thread merges
  it once green. It stays switched off until his yes; every email waits on his tap.
- **Brain fix:** PR 236 merged 8:54 PM (55 of 56 company questions right); PR 245 merged. Install dispatched (brain workflow,
  8:58 PM). Next session: confirm the brain install run finished green.
- **Money-finding loop:** being built at full scale: scouts all the time (GitHub, Hacker News, Reddit SaaS, Hugging Face,
  papers, YouTube, every reel Akhil sends), idea cards with sources (a source link must open, made-up sources dropped),
  scoring on data, weekly top 3 to the 7-model council, 14-day tests, live "Idea pipeline" page in the CEO Room, Telegram alert
  for high scorers. Existing ideas and existing products also go through the loop. Runs on free models and free GitHub
  runners. New products, public posts, spending, accounts and legal still wait on Akhil's tap.

### Tonight and tomorrow (automatic unless marked Akhil)
- **12:05 AM IST, 24 Dec:** midnight deploy routine ships the white design (PRs 209, 207), kit email, privacy page and the
  Search Console tag (PR 241). It runs every check and restores the previous deploy if a check fails.
- **24 Dec morning (Akhil):** buy the SSC CGL kit for ₹199 once; Claude checks the kit email and sheet link, then refunds it
  (Akhil's yes on the refund).
- **9:30 AM IST, 24 Dec:** reminder for Akhil to press Verify in Google Search Console.
- **10 PM IST daily:** gold demo results on Telegram (gold-demo-daily).
- **Free agents keep running without Claude:** marketing swarm and tap queue, night coder (05:45 IST), hourly world health,
  brain on Oracle, deals poster, notion-sync.

### Waiting on Akhil: decisions (short)
1. Gold: real account size and broker; funded account or own account after the R&D comes back; real money on 31 Dec (his yes).
2. The five products under rebuild: keep selling meanwhile, or free for now.
3. Sales desk switch-on, and each sales email (tap).
4. EU/UK VAT choice for selling abroad (seller-of-record, own VAT, or closed).
5. Amazon sign-ups and any KDP publishing (yes per item).
6. KalpaGRStyle joins the demo account on 31 Dec (planned); chat extension name round 4.

### Waiting on Akhil: laptop steps (short)
- Oracle: create the free Ampere (A1) server for the company brain.
- GitHub: set the coder token's Pull requests permission to write.
- PinVeil: pick the domain and add its secret key.
- Gumroad: publish the agent template changes.
- Telegram: make the test bot for the Serverless check and save its token.
- PayPal: add the PayPal keys to Netlify once PayPal verification clears (PayPal and Dodo both wait on the platforms).
- Cloudflare Workers AI: check the token (401/402 errors).
- Replit: decide which projects to keep before 9 Jan.

## 0. Late changes, 23 Dec 8:30 PM IST (these win over anything older below)

- **Gold bot:** the demo lost about $240 on v2.0 since 5:08 PM. An investigation is going through every trade since then (strategy, settings or bug); if v2.0 is the cause, the demo goes back to the version with the best real demo record. Akhil (8:14 PM): "I will use real money on Dec 31", so 31 Dec stays his call on the day. Before then: hard limits for the real account (small fixed risk per trade, a daily loss limit that stops trading for the day, a total loss limit that pauses the bot and alerts him), a daily demo report until 31 Dec, and the real worst day plus lot sizes per account size so he picks with real numbers. Advice given: start with money he could lose without hurt; account at least 10 times the worst loss, or a smaller account at minimum lot.
- **Brain answers fix (PR 236 line of work):** 55 of 56 real company questions right, up from 35. Akhil said "Merge and install" (8:22 PM). Owner: the brain thread.
- **Kaggle:** Akhil's Kaggle key is in GitHub and unused; it is being set up as the brain's free heavy-work engine (weekly free GPU time; not always on).
- **Tab Lifeboat privacy page:** rewritten and merged (his yes), live with the midnight deploy. Then paste the link in the Chrome Web Store when the review clears.
- **Sales desk (Sellbird-style):** built, stays switched off until his yes; up to 5 lawful company emails a morning as cards he sends himself from Gmail; no cold email to the EU, UK or personal addresses. Akhil clarified Sellbird was an example: the agents should keep finding money ideas on their own (a scored, learning money-finding loop).
- **Research before every build:** papers and white papers are a fixed step for every world, live or being built; rebuilds run side by side.

## 1. Open workstreams (state on 23 Dec, next step, owner)

### Kit email and the midnight deploy
- **State:** the kit mailer is done. A Google Apps Script web app in the support Gmail sends the buyer their kit; the 6 kit
  sheets (TGPSC Group 2, TGPSC Group 3, GATE 2027 CS, SSC CGL, UPSC CSE 2027, Tax & SIP Planner) sit in the support Drive,
  shared "anyone with the link can view" (Akhil's yes, 23 Dec). Netlify has KIT_MAIL_URL, KIT_MAIL_SECRET, KIT_LINKS and
  KIT_SALES=on (Akhil added them himself on 23 Dec, checked the same evening). KIT_SALES=on opens ₹199 kit sales to every
  buyer after the deploy.
- **Midnight deploy:** a Claude scheduled routine runs at 12:05 AM IST on 24 Dec (Akhil picked "midnight"). It ships the
  white design (PRs 209 and 207) and the kit email together, runs every check first and restores the previous deploy by
  itself if a check fails. Netlify deploys are batched: 300 free credits a month, 15 per deploy
  (`python3 00-hq/tools/deploy_budget.py --site kalpa-labs`). A deploy that goes wrong is undone with `netlify-restore.yml`
  (puts an earlier built deploy back, costs no credit).
- **Next:** 24 Dec morning, check the deploy went live (`python3 00-hq/launch/smoke.py`), then the ₹199 test buy (below).
  Owner: Claude for the check, Akhil for the buy.

### The ₹199 test buy
- **18 Dec test:** paid and refunded. Razorpay shows the refund processed on 18 Dec to Akhil's UPI. Razorpay says a normal
  refund reaches the bank in 5 to 7 working days, so it is due by about 29 Dec; if not, Akhil gives the refund reference to his
  bank (the reference is in Razorpay, not written here). That test found the webhook 502 and the missing kit email, both fixed.
- **Next:** 24 Dec morning, after the midnight deploy, Akhil buys the SSC CGL kit for ₹199 once; Claude checks the kit email
  arrives with the right sheet link, then refunds it from Razorpay (Akhil's yes on the refund). Owner: Akhil buys, Claude checks.

### White design
- **State:** Akhil's rule (23 Dec): every Kalpa page uses the white, professional look with the trees and animations, never a
  dark or black theme. The UI pass (PR 209, one type and spacing system on every page) and the 23 Dec live-check fixes
  (PR 207) are merged and go live in the midnight deploy. Tap animation on every touch, 20 UX patterns, 17 design-polish checks.
- **Next:** after the deploy, a 390 px phone tap test on the live site in light mode (`site-taps` check, `phone-tap.yml`).
  PR 240 (SEO rows 22-25 and the 20 micro-interactions kit: toasts, undo countdown, slide to confirm at checkout, streak
  flame) is open as a draft and is not in tonight's deploy. Owner: Claude.

### Product audit and rebuild plan (production platform on k3s)
- **Akhil, 23 Dec:** too many products are "basic HTML templates", not fully working applications people pay for; rebuild with
  the best GitHub repos and all 400+ engineering standards. He also wants one free production platform.
- **Plan (started 23 Dec, thread "Make every Kalpa product truly sellable"):**
  1. Honest audit of every product: what it really does today, real usage numbers, top 3 competitors, best open-source base.
  2. A ranked plan: rebuild, improve or drop, by how much each can make worldwide. Akhil sees this first.
  3. Rebuild one at a time: real features, payments, every standard, tested like a customer on a phone; shown before live.
  4. Platform: Kubernetes (k3s) on the free Oracle server with a proper database, events, monitoring, backups and automatic
     deploys, all free and open source; each product a real app, microservices only where they genuinely help. Akhil's
     correction (23 Dec): "the best tool for each product, not Kubernetes for its own sake"; the test is a real, fully working
     product people pay for. The brain gets runbooks to build, deploy, watch and fix, still through Akhil's tap for each change.
- **Next:** the audit and ranked plan, with what fits in the free limits, before any server change. Owner: Claude, then Akhil picks.

### SearchMyAIChats rebuild
- **Akhil, 23 Dec:** the current extension claims a lot and is too basic to pay for.
- **Research (23 Dec):** rivals AI Toolbox (about 40,000 users, $9.99 a month) and Superpower (about 100,000 users, $15 a month,
  reviews call it spammy and bad for privacy); none of the big ones covers Copilot. Users complain that search misses old chats,
  results don't jump to the right message, and there is no one search across all the AIs. Ours today: search by meaning fails,
  the page claims a DeepSeek import that doesn't exist, and about 12 features sit behind a Pro plan nobody can buy yet.
- **Building:** real search by words and meaning on the user's own computer, in English, Telugu and Hindi; results jump to the
  exact message with a link back to the original chat; a guided import for each AI including Gemini; a clean white one-step
  welcome. Claim to use only once tests prove it: "one search box for all your ChatGPT, Claude, Gemini, Grok, Perplexity and
  Copilot chats". Price comes later from the rival data, shown to Akhil before anything goes live.
- **Waiting on Akhil:** his Gemini export file for the real-account test. Checks: `chat-vault.yml`. Owner: Claude.

### Self-hosted multi-model brain on Oracle
- **State:** the brain (`00-hq/brain/`, service `kalpa-brain`) runs on the second Oracle server (the n8n box, 1 GB RAM). On 23 Dec
  it answered 12 of 56 test company questions before the day's fixes and 27 of 56 after; Akhil said that is not enough.
- **Merged 23 Dec:** PR 217 (multi-model routes, plan check, knowledge base), PR 231 (Notion pages in the status check), PR 235
  (retries by error type: a passing 503 retries once instead of cooling the first-choice model for an hour; a refused key cools
  24 h; installed on the server 23 Dec evening), PR 237 (brain-watch retrying checks).
- **Open:** PR 236 (live company facts, hybrid search, no bare "I don't know", the 56-question test; draft). Plan in progress:
  an open model on our own server (llama.cpp or Ollama) so the brain never stops when free API limits run out, a router that
  sends each question to the best free model with a second model checking the answer, target 50 or more of 56. Oracle's
  OCI Generative AI is being checked on Oracle's own pricing pages (believed mostly paid). The bigger Ampere A1 server
  (4 CPUs, 24 GB free) waits on Oracle capacity in Hyderabad ("Create Oracle A1 server for the brain").
- **Known faults seen in the brain's log on 23 Dec:** the Cloudflare Workers AI models answered "key refused" (HTTP 401) and
  one Groq model answered HTTP 402; the brain-watch backup-model check failed the same day. The Cloudflare token or its
  Workers AI permission needs checking (Akhil sets tokens). Owner: Claude (plan), Akhil (any server change, any token).
- **Replaced on 24 Dec** (Akhil: "Remove that dependency"): the free builder now builds and merges by itself, no tap. (23 Dec said "Keep my tap".)

### Gold bot v2.0, go-live on 31 Dec, Saturday retrain, mistakes journal
- **State:** gold bot v2.0 has traded on the MetaQuotes demo account since 5:08 PM IST, 23 Dec, on the gold-bot Oracle server.
  It stays the version for real money. 18 quant ML versions were tested across 3 runs and none beat v2.0 on fair tests, so
  none were added. The advisory desk (`gold-advisor-shadow.yml`) runs in shadow mode.
- **Hourly forecast:** PR 214 (merged) makes the 24-hour forecast refresh every hour (`gold-forecast-feed.yml`).
- **Mistakes journal:** `07-trading/research/mistakes-journal.md`, written by `research/quant_ml_mistakes.py` from v2.0's trades
  since 2017. Biggest losers: wild volatility, sells, the London-New York overlap; best: buys, no news near, inside the Asian range,
  calm volatility, trades with the 4H structure.
- **Saturday retrain:** `quant-ml.yml` runs every Saturday 8:30 AM IST: retrains on the bot's own losing trades and rewrites the
  journal; each change is checked against the last 2 years. **Promotion to the bot only on Akhil's yes.**
- **31 Dec plan:** by 30 Dec a one-page go-live plan (lot size, daily loss limit, stop rules) for Akhil. Real money starts only on
  his yes on the day (31 Dec). KalpaGRStyle joins the demo account on 31 Dec. The demo bot is never changed without his yes.
- Owner: Claude (plan), Akhil (yes, broker keys, real money).

### Deals posting and PR 239
- **State:** PR 239 merged 23 Dec: the deals poster starts on time from a timer on the Oracle server and alerts when the channel
  goes quiet. First on-time post was set for 8:05 PM IST, 23 Dec. Deals posts go out by themselves under Akhil's earlier go.
- **Amazon Associates:** store id kalpalabs21-21; on 23 Dec Akhil added the public channel page (`t.me/s/` form of the Telugu
  Deals channel) to his Website and Mobile App list and Amazon showed "updated". Some Indian internet providers block t.me in a
  browser; Amazon checks it from its own network. Affiliate links come through the Cuelinks API (ASCI disclosure on every post).
- Owner: agents (posting), Claude (fixes).

### Marketing tap queue and the Sellbird-style sales plan
- **Tap queue:** the marketing autopilot (`promo-autopilot.yml`, `00-hq/marketing/autopilot/`) puts each public post on a card
  in Akhil's private chat with the Kalpa bot; he taps approve or skip. On 23 Dec 4 cards waited (TGPSC Group 3 international
  relations memory tricks, drops at 8:30 PM if not tapped; GATE CS C programming tricks; a Telugu free study tracker post for
  24 Dec; TGPSC Group 3 science achievements for 25 Dec). The Tab Lifeboat directory and review-site pitches each need an account
  or an email in Akhil's name, so each is shown to him in full first.
- **Sellbird-style plan (Akhil, 23 Dec: "use this concept Sellbird and enhance our marketing team or sales team"):** build
  Sellbird's good ideas into our own sales team on free models: find the right buyers worldwide for each product, score them,
  write a personal message for each with follow-ups. Every message goes to the approve-or-skip queue before it goes out in his
  name; nothing is sent in bulk (spam rules). Sellbird itself was not adopted: it needs a paid plan and sends cold email in his
  name. Plan and build shown before anything turns on. Owner: Claude, then agents; Akhil taps.

### PayPal and Dodo verifications
- Akhil, 23 Dec: "i uploaded paypal and dodo both are waiting in verification pending from platform side". Both wait on the
  platforms. PayPal's keys are not yet in Netlify (checked 23 Dec). Razorpay (live) serves India; PayPal will serve buyers
  abroad once verified. Owner: the platforms, then Akhil adds the keys.

### Chrome Web Store privacy link (Tab Lifeboat)
- The privacy page is `kalpalabs.dpdns.org/tab-lifeboat/privacy`. The store locks listing fields while an update is in Google's
  review, so the privacy-link field was greyed out on 23 Dec; do not cancel the review to unlock it. The publisher name (under
  Account) should still be editable: set it to "Kalpa Labs". A thread is rewriting the privacy wording line by line against what
  the extension really does, the store's rules and India's and Europe's privacy laws (thread "Review Tab Lifeboat privacy page").
- **Next:** when the review clears, remind Akhil to paste the link, with the improved wording ready. Owner: Akhil pastes.

### Search Console (PR 241)
- The site is added in Search Console under the business Google account. PR 241 adds the verification tag to the home page;
  Akhil said "Yes, merge 241" (23 Dec) once its checks pass. It goes live with the next deploy. Owner: Claude.

### Reels standards
- Every checklist from Akhil's reels becomes a Kalpa standard for every product, every time. Files in `00-hq/standards/`
  (launch exposure 20, pen-test 20, trading quant mistakes 20, anti-clone 16, admin page 12) plus the engineering list,
  20 UX patterns, 20 SEO checks (now with rows 22-25 in PR 240), 17 design-polish checks, the 20 micro-interactions (PR 240)
  and the 15 project docs. Reels he shares are gone through frame by frame; useful tools get added (examples on 23 Dec:
  DeepSeek Harness, skill-distill PR 238 for the research desk, the SEO and micro-interaction reels in PR 240).

### DeepSeek Harness (23 Dec)
- Official DeepSeek, MIT, free. Merged: PR 232 (optional DeepSeek Harness engine for the night coder, off until
  `oracle-coder-deploy` runs with engine `dsh`), PR 234 (agent drafts: leaked-reasoning and trust-claim checks, strict judge
  reading, marked context cuts), PR 235 (brain retries). Notes: `00-hq/research/deepseek-harness-2026-12-23.md`.

### Other open items
- Replit: Akhil picks which projects to keep before 9 Jan (Replit says deletions may start then).
- Ledger Peaks at ₹4,999 approved 22 Dec. Chat extension name: rounds offered, round 4 waits.

## 2. Akhil's standing rules (all products, every time)
- Only genuinely free tools and models; no paid plans, no card on file. Never Claude for running the company: the worlds run on
  workflows, n8n, GitHub and free models.
- Everything is for the whole world, not India only (22 Dec).
- White, professional design with the trees and animations on every page; never a dark theme (23 Dec).
- Never show his street address anywhere, and never link the code repository publicly.
- Public posts need his tap (approve or skip). He never markets or promotes himself; the marketing and sales agents do.
- Real money (gold bot live trading) needs his yes on the day. The demo bot is not changed without his yes.
- Building needs no tap since 24 Dec (autoship merges its own checked builds); every other merge, and going live, as before.
- Secrets, accounts, sign-ins, payments, legal sign-off and messages to customers stay with him.
- Nothing goes live until complete and tested; show him what was built first; test like a real customer on a phone.
- Research first, cross-check every claim three times, business advice rests on data with sources.
- Razorpay (live) for payments everywhere, PayPal for buyers abroad.
- The full list with dates: `00-hq/brain/knowledge/owner-rules.md`.

## 3. Runbooks (how to run each server and workflow)
All are GitHub Actions in `.github/workflows/`; Actions > workflow > Run workflow. Telegram notes go to Akhil's private chat only.
- **Company brain (Oracle n8n box):** `brain.yml` action `install` (copies the code, writes keys from GitHub secrets, restarts),
  `status` (memory, service state, last 25 log lines, Notion index), `restart`, `stop`. The push to main only tests; to deploy,
  run it by hand with the action `install` and the host input set to the n8n box's address (the repo variables
  BRAIN_HOST and N8N_ORACLE_HOST are empty, so the deploy step is skipped without it). It refuses the gold-bot server.
- **Brain knowledge:** `brain-kb.yml` rebuilds the knowledge base on every merge to main and nightly (every Markdown file, open
  tasks, products, merged PRs); the brain downloads it within 3 hours. `notion-sync.yml` keeps the "Kalpa tasks & PRs" table in
  the Notion wiki current (every 4 h; cron can run late; run by hand to refresh). The brain re-reads the wiki pages itself.
- **Brain watch (Cloudflare Worker):** `brain-watch.yml`: heartbeat every 5 min from the box, state copy in D1, backup model,
  a Telegram note if the brain is quiet for 45 min. Run it with the host input to install the heartbeat on the box.
- **Night coder (same box):** `oracle-coder-deploy.yml` modes install, smoke, run, pushcheck; engine keep, claude or dsh.
  Tasks in `00-hq/agents/coder-queue.md`; it opens draft PRs only. Backup on a free runner: `coder-backup.yml`.
- **n8n (same box):** `n8n-oracle-deploy.yml`, `n8n-watchdog.yml` (Telegram every 30 min while down), `oracle-backup.yml`
  (GitHub starts what the Oracle timer missed). The older Render n8n stays until Akhil's OK to pause.
- **Gold bot (gold-bot Oracle server, never touched by other jobs):** `gold-bot-deploy.yml` (install or update the EA, keeps the
  MT5 login), `bot-status.yml` and `gold-grstyle-check.yml` (read-only looks), `gold-forecast-feed.yml` (hourly forecast),
  `gold-advisor-shadow.yml` (advisory desk, shadow), `quant-ml.yml` (Saturday retrain and journal), `final-round.yml`.
- **Agents:** `agents.yml` hourly (every world in parallel, free models), `facts-audit.yml` every 2 days, `agent-eval.yml`
  (before and after scores), `heartbeat.yml` (are the always-on agents running), `worlds-health.yml` (hourly health from Oracle).
- **Marketing and deals:** `promo-autopilot.yml` (tap queue, own brand accounts), `marketing-ml.yml`, `deals-poster.yml`
  (now started on time by the Oracle timer, PR 239), `deals-campaign-check.yml`.
- **Website:** Netlify site kalpa-labs is not linked to GitHub; deploys come from a staged build (the midnight routine, or a
  session in Akhil's own cloud environment). Before any deploy run `deploy_budget.py`; after it, `smoke.py` and the 390 px tap
  test. Undo with `netlify-restore.yml`. Checks: `quality.yml` on every push, `site-scorecard.yml`, `lighthouse.yml`, `nuclei.yml`.
- **Daily notes:** `daily-brief.yml` 9 PM IST; the brain's own report 8:45 PM IST; `exam-alerts.yml` 7/3/1-day reminders.

## 4. If Claude is out of usage
The brain answers Akhil in the Kalpa bot from this page, the repo docs and the Notion wiki, starts only the safe jobs in its
menu, and brings him a Yes / Skip card for anything else. Free-model agents keep working hourly. Nothing that spends money,
posts publicly, merges or deploys happens without his tap.
