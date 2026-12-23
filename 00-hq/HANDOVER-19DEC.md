# Handover, 19 Dec 2026

Each team adds its own section. Not legal advice; Akhil decides anything public.

## Marketing (swarm, 19 Dec 2026)

Runs on its own, with no Claude: `agents.yml` (free models: the queue run, Vigil, `swarm.py advance`, `team_watch.py` legal) and
`promo-autopilot.yml` (Post/Skip cards and posting after Akhil taps). Nothing posts without his Post tap.

Done and merged on 18-19 Dec:
- PR 117: 26-agent team v3 plus ML (hook scorer, timing bandit, trend radar, A/B).
- PR 121: campaign cards so the judge sees the product facts.
- PR 136: legal reads only whole packs, and a failed legal review is retried once.
- PR 142: Map Story and PinVeil launch campaigns (`"prelaunch": true` in products.json, facts in `00-hq/marketing/launch/`).
  Launch posts write LINK_HERE, name no prices and wait until each product passes the production-grade check.
  Lens now runs the queue's own lint before legal.
- PR 145: legal checks the site-wide details once per pack (SITE-WIDE block pointing to /terms), not in every post.
  Sources are in `00-hq/research/legal-social-posts-2026-12-19.md`. Also adds the autopilot `bio` action.

State at 10:35 UTC, 19 Dec:
- Tips campaign M-tips-b3-2026w51 stopped after 2 legal reviews (the old per-post rule). Leave it; w51b covers the same topics.
- M-tips-b3-2026w51b gets a queue-lint rewrite (copy-r3), then legal.
- M-b3-tracker-2026w51 round 2 is being written, then legal under the new scope.
- M-b8-map-story-launch and M-b8-pinveil-launch start on the next agents run after PR 142.
- Telegram channel description: done 19 Dec 10:35 UTC; the `bio` action added the terms page link and read it back.

Left to do (no Claude needed unless something fails):
1. Watch for packs reaching Akhil's Post/Skip queue: autopilot status, or the outbox in `00-hq/knowledge/marketing/outbox.json`.
2. When Map Story or PinVeil goes live: set `link`, `grade: pass`, `checked_at` and `evidence` in products.json after the
   production-grade check. The queue then fills in LINK_HERE and offers the launch posts.
3. PinVeil prices are not approved: launch posts name none. Map Story prices sit only on its page (PR 139, open).
4. Legal cap is 4 reviews a day (IST). On 19 Dec legal.json shows 6 tasks with that day's date; worth a look.
5. Working notes: `/mnt/project-files/.task-notes/cmsg_01RnpDjgRqoxNGUMzd4qz4rQURnf5zbC8ijMApkD6Aq5Kq/working-notes.md`.


## AI Chat Vault

Full handover: `04-extensions/chat-vault/HANDOVER.md`. Feature plan: `04-extensions/chat-vault/PLAN.md`. Research: `04-extensions/research/next-extensions-2026-12-19.md`. Branch `research/next-extensions-2026-12-19`, draft PR 143 (not merged). **Update 22 Dec 2026:** built end to end: vault screens, side panel, icons, 31 unit tests and a real-Chrome customer test on GitHub (44 checks pass; screenshots on branch `shots/chat-vault`); Pro prices in the site catalog, off sale. The tables below are the 19 Dec snapshot; current status is section 2 of `04-extensions/chat-vault/HANDOVER.md`. Left for Akhil: final name, a `/chat-vault/` page with the store privacy policy, his go for sale and store upload, PayPal keys.

Akhil picked AI Chat Vault on 19 Dec 2026 ("focus on this … include all the best features … build it money worthable"). Claude usage ran low mid-build, so this file says exactly what exists, what is left, and in what order. **Nothing is on the Chrome Web Store, nothing is public, payments are off** (root CLAUDE.md rule 9).

### 1. What is done (in this branch, `research/next-extensions-2026-12-19`, draft PR 143)
| Part | File | State |
|---|---|---|
| Market research and ranking (10 ideas, top 3) | `04-extensions/research/next-extensions-2026-12-19.md` | done |
| Feature plan, Free vs Pro, prices, risk read of each site's terms | `04-extensions/chat-vault/PLAN.md` | done |
| Manifest: only 9 AI-site hosts, storage, unlimitedStorage, sidePanel; Kalpa site optional | `wxt.config.ts`, `lib/hosts.ts` | written, not yet built |
| Data model, message keys, merge of repeated saves (keeps stars, no duplicates) | `lib/model.ts` | written |
| Page → Markdown (code, lists, tables, links), code language detection | `lib/md.ts` | written |
| Readers for 7 sites (ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity, Copilot), newest markup first + fallbacks | `lib/sites.ts` | written; never tested on the live sites (we can't log in) |
| Importers for official exports: ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok, Perplexity (beta); json or zip | `lib/importers.ts` | written |
| Vault database (IndexedDB): save/merge, folders, prompts, trash with Undo, backup dump/restore | `lib/db.ts` | written |
| Search: BM25 + typo + prefix (MiniSearch), filters read from the query ("from claude last week with code"), snippets | `lib/search.ts` | written |
| Exports: Markdown with front-matter, JSON, printable page (PDF made locally), Obsidian zip | `lib/export.ts` | written |
| Smart tags (TF-IDF, local) | `lib/tags.ts` | written |
| Passphrase-locked backups (AES-256-GCM, PBKDF2 600k) | `lib/crypto.ts` | written |
| Pro: offers, free limits, restore by payment id, daily re-check; `PAYMENTS_ON = false` | `lib/pro.ts` | written, switched off |
| Settings (consent, auto-save per site, page button) | `lib/settings.ts` | written |
| Page reader + Save button + auto-save (opt-in) | `entrypoints/content.ts` | written |
| Background: save handler with input checks, side panel, Alt+Shift+S shortcut, trash cleanup | `entrypoints/background.ts` | written |

### 2. What is left, in order (each step: build → test → tick)
1. **Install and compile:** `cd 04-extensions/chat-vault && npm ci && npm run compile && npm run lint`. Fix type errors (none run yet).
2. **Vault page** `entrypoints/vault/` (index.html, main.ts, style.css using `assets/tokens.css`, Anek Latin + Rozha One, `public/tap.js`): welcome + consent screen (`#welcome`), search box with chips (Ctrl+K), results with prompt + answer + date + site + "Open original", chat reader with star per answer, folders, tags, pin, bulk select with Undo, Starred answers, Code snippets, Prompts, Import (file picker, several files), Backup/restore (plain; Pro: locked), Settings & privacy proof page, Pro card ("opens soon" while `PAYMENTS_ON` is false), demo vault button (`lib/demo.ts`, 6 sample chats). Follow `00-hq/design/UX-PATTERNS.md` (20) and fill `design/ux-check.md`.
3. **Side panel** `entrypoints/sidepanel/`: "Save this chat" (sends `save-here` to the tab), quick search, "Open vault".
4. **Icons**: `public/icon/{16,32,48,96,128}.png` (a vault/leaf mark in Kalpa green); `tools/icons.mjs` renders an SVG with Playwright.
5. **Unit tests** `tests/*.test.ts` (vitest + happy-dom + fake-indexeddb): fixture HTML per site (from the selectors in research), every importer with a small sample of each format, merge, query parser (dates, sites, code), search ranking, exports, zip, crypto round trip + wrong passphrase, pro state.
6. **E2E** `tests/e2e/vault.e2e.mjs` (Playwright `launchPersistentContext` + `--load-extension`; `context.route` serves a fake `https://chatgpt.com/c/test` page): consent → save from page → search → open → export → delete + Undo; screenshots at 1280 px and 390 px, light + dark.
7. **Kalpa checks:** `python3 00-hq/tools/eng_check.py b4 --md` (no FAIL), `node 00-hq/design/polishcheck.mjs`, 20 UX rows, the 10 "normal user" tests.
8. **Payments (off):** add `chatvault-month-in` ₹199/30 days, `chatvault-year-in` ₹1,499/365, `chatvault-month-intl` $4.99, `chatvault-year-intl` $39 to `00-hq/site/netlify/functions/_apps/catalog.json` with `"on_sale": false`, `"unlocks": "chatvault"`; run the site's pay tests. Turn on only after Akhil's "go" and his PayPal keys.
9. **Store (Akhil, laptop):** pick the final name (clashes: "Chat Vault – AI Chat Backup & Export", "ChatVault"); the store gives 2 slots and Tab Lifeboat uses 1, so this fills slot 2; privacy policy page; upload only after his "go".

### 3. What runs without Claude
- GitHub Actions can run steps 1, 5, 6, 7 once a workflow `chat-vault.yml` is added (copy `.github/workflows/tab-lifeboat-*.yml`: `npm ci`, compile, lint, test, e2e with `npx playwright install --with-deps chromium`).
- Steps 2–4 are code to write: the n8n/OpenRouter agents can draft them from this file, but a person or Claude must review before merge.
- Nothing deploys by itself: a Chrome Web Store upload and turning on payments both need Akhil.

### 4. Key facts (sources in PLAN.md and the research note)
- Rivals charge $2–15/month; multi-site organisers are small (Sortbase 10K, Echoes 9K, LLMnesia 2K users), single-site leaders are large (ChatGPT Exporter 200K, Superpower 100K).
- Top complaints about rivals: newsletter spam (18), breaks after site changes (~17), paywalls (~9), privacy fears (~9), slow pages (8), data loss (5).
- 2025 incidents: extensions with 8M+ and ~900K users sent people's AI chats to outside servers. Our pitch: no server, only the AI sites' permissions.
- Site terms: importing official exports is lowest risk; reading the open page on click is low–medium; never call private APIs or bulk-fetch history.

## Map Story (19 Dec 2026, b8)
Done: PR 52 (policy pages 1.0, Hyderabad + email only, Akhil "Merge all 5") and PR 139 (Map Story) merged to main.
Sample video self-test on GitHub (map-story-orders run 50476293090) passed with the real free models; video is the run's artifact.
Razorpay items mapstory-in (₹299 skill) and mapstory-video-in (₹499 video) are on_sale true in main. PayPal items stay off and
their buttons are hidden in the HTML (comments show how to put them back).
Left, in order:
1. Akhil (laptop, GitHub Settings > Secrets and variables > Actions > Variables): add MAP_STORY_ORDERS = on. Without it the
   video order queue does not run (paid video orders would wait). Check NETLIFY_SITE_ID variable and NETLIFY_AUTH_TOKEN secret exist.
2. One Netlify deploy of 00-hq/site from main (deploy session in the "kalpa-labs" env). This puts /terms, /refunds,
   /shipping and /map-story/ live.
3. Live test from a phone: /map-story/ loads, Pay ₹299 opens Razorpay, /terms opens. Then check the next map-story-orders
   run uploads the skill zip (log line "skill zip: uploaded").
4. PayPal later: set PayPal Business keys in Netlify, flip mapstory-intl / mapstory-video-intl on_sale true in
   00-hq/site/netlify/functions/_apps/catalog.json, restore the two commented buttons, update tests/mapstory.test.mjs.
Notes: 08-microapps/map-story/README.md, research/legal-read-2026-12-19.md.

## Auto-deploy pipeline (autoship, 19 Dec 2026)

**State:** draft PR 144 (branch `autoship/pipeline`, head a63ae56). Not merged. Merge needs Akhil's yes.

**Can any existing free job deploy what is on main to Netlify today? No.** The Netlify site is not linked to GitHub, and no
workflow on main deploys it. Every deploy so far ran from a Claude session in Akhil's cloud environment. PR 144 adds the
first free one (`.github/workflows/autoship-deploy.yml`).

**What PR 144 adds (all free GitHub runners + Oracle timer + free models, no Claude):**
- 09:55 + 15:55 IST `autoship.yml`: Lighthouse on the live pages + Kalpa checks + GitHub search -> free model proposes small
  changes (real evidence only) -> free coder -> gates (rules in `00-hq/autoship/policy.json`, Kalpa quality + sloplint +
  lighthouse on the exact commit, independent free-model review) -> squash onto main.
- 20:25 IST `autoship-deploy.yml`: stage site (`00-hq/launch/stage_site.sh`) -> only if every change since the live commit
  was made by autoship (or Akhil sent `/shipgo`) and the Netlify budget allows -> draft deploy -> pen test + 390 px taps ->
  production -> live smoke + pen test -> restore the last good deploy if it fails -> Telegram note.
- Pause from the phone: Telegram `/shipoff` (`/shipon`, `/shipgo`, `/shipstatus`), or GitHub variable `AUTOSHIP=off`.

**Tested:** unit tests 87 pass (incl. code -> rules -> squash merge -> deploy plan in a throwaway repo); on GitHub with no
Claude: Lighthouse x3 OK, research found 4-5 real ideas per run with free models, deploy plan staged the site and correctly
held 13 older non-autoship commits (111 files differ from live: payments PRs 103/109/115, privacy page, design pass).

**Not yet proven, left to do:**
1. The free coder has not yet produced an edit that reached the gates (rehearsal 1: queue file counted, fixed in a63ae56;
   rehearsal 2: model returned no edits). Next rehearsal on PR 144 or the first real run will show it. If coder output
   stays empty, try the `code` route's 2nd/3rd models first (gpt-oss-120b on Groq) in `cmd_code`.
2. A real Netlify deploy + rollback has never run: needs the GitHub secret `NETLIFY_AUTH_TOKEN` (Akhil, laptop:
   Netlify > User settings > Applications > new access token; GitHub > kalpa-labs > Settings > Secrets > Actions).
3. After merge: run `n8n-oracle-deploy` once (host 129.159.237.246) so the Oracle timer gets the 3 new slots
   (oracle-backup.yml starts them meanwhile).
4. The 13 held site changes go live only after Akhil sends `/shipgo` in the bot chat (his go covers payments/legal text).
5. Optional: GitHub > Settings > Actions > "Allow GitHub Actions to create and approve pull requests" so each autoship
   merge also leaves a PR record.

Details: `00-hq/autoship/README.md` (on the PR branch).
## PinVeil (A511, 19 Dec 2026)
Akhil (19 Dec, 4 PM IST): "do everything run automatically and deploy in production". Standing go applies: free early access, no prices, no checkout, no domain.
Done: code merged (PR 138); live page has no prices ("Free" early access + "Coming soon" tiers, sign-up by email to the business address); `stage_apps.sh` now stages it at `/pinveil/` with canonical/sitemap on kalpalabs.dpdns.org; `pinveil.yml` runs unit + 390 px Chromium tests on every change automatically.
Steps left (deploy session in the `kalpa-labs` cloud env, the only one that reaches Netlify):
1. Batch with the next site deploy (deploy_budget.py first): DEPLOY-SITE.md steps 1-3, then `bash 00-hq/launch/stage_apps.sh $S` adds `/pinveil/`. Draft deploy, then `test_tap_sweep.py <draft>/pinveil/`, then `--prod`.
2. Live check from outside on a phone: `/pinveil/` loads, set a test PIN, unlock in Shuffle, Earphones and Phone Veil; `/pinveil/privacy` and `/pinveil/phone` open.
3. Add `"pinveil": {"url": "https://kalpalabs.dpdns.org/pinveil/", "checks": ["page","headers","tap"]}` to `00-hq/launch/smoke-targets.json` so the 6-hourly smoke run watches it; add it to the Kalpa Launch checklist in the Kingdom control room.
Waiting on Akhil: name PinVeil (pinveil.com/.in free on 19 Dec), prices (proposed Free / ₹999 / ₹2,999 a month), domain purchase.
22 Dec: worldwide prices proposed in USD (Free / $19 / $49 a month, PayPal abroad; India ₹999 / ₹2,999 by Razorpay) with sources in `08-microapps/research/pinveil-2026-12-22-worldwide-prices.md`; pinveil.com still free on 22 Dec ($12.08 first year at Namecheap).
22 Dec: cross-device Phone Veil built: QR pairing through `/pinveil/api/relay` (site function `pv-relay.mjs` + Blobs store `pinveil-relay`, ships with the site deploy, no new secret), end-to-end encrypted in the browser. Deploy steps above are unchanged; at the live check also pair a second phone by scanning the QR. Next build: server check of the PIN (Pro), Telugu/Hindi page.

## Tab Lifeboat 2.7: share tab groups, refer a friend, schedules, focus timer, starter packs (19 Dec 2026)
Branch `feat/tab-lifeboat-share`, draft PR. Nothing is merged, nothing went to the Chrome Web Store, prices unchanged, Pro payments still off.

**Built (code + unit tests, 292 pass; all GitHub checks green on 22 Dec):**
- Share any saved session, any tab group inside it, or the tab group you're in (popup "Share this tab group"): WhatsApp, Telegram, email, text message, X, Copy link, QR code, system share sheet. Tabs travel inside the link after `#` (deflate-raw + base64url, spec `04-extensions/docs/share-spec-2.7.md`), so nothing is stored on our server and the friend needs no account. Tracking bits and sign-in codes are stripped; password-reset, OAuth and home-network pages are left out, and the person is told. Free shares 20 tabs per link, Pro 100. Code: `04-extensions/src/lib/share.ts`, `lib/share-ui.ts`.
- Friend's side: web page `00-hq/site/tab-lifeboat/s/` lists the tabs (works without the extension); with the extension, "Open all in Tab Lifeboat" opens our own preview page `entrypoints/share/` where the friend taps Open all (opens as coloured tab groups) or Save for later. Settings also has "Open a link someone sent you".
- Refer a friend: invite code made from a secret kept only in the browser (`lib/refer.ts`); friend gets 7 extra days of Pro once; inviter gets 1 month of Pro per friend who pays (credited after 14 days, cap 12 a year, never for installs or reviews: Chrome Web Store policy). Server: `00-hq/site/netlify/functions/_tlb/core.mjs` (refCode, creditRef, claimRefs), `tlb-ref.mjs`, `tlb-buy.mjs?ref=`; 7 new server tests pass. Invite page `00-hq/site/tab-lifeboat/invite/`.
- Scheduled tab groups (Free 1, Pro 20): open a saved session at a time on chosen days, optionally save and close it later (`lib/schedule.ts`, settings card "Open tabs on a schedule").
- Focus timer (Pro): the tab group you're in gets 15-90 minutes, then it's saved and closed; minutes left on the toolbar badge (popup).
- Starter packs (6, shipped inside the extension, `lib/packs.ts`): exam prep India, job hunt, learn to code, morning news, research, plan a trip.
- Product page demo: 3-step CSS demo on `04-extensions/site/index.html`. Pro list updated (3 new lines). Version 2.7.0.
- Research: `04-extensions/research/v27-share-referral-2026-12-19.md`, `v27-unique-features-2026-12-19.md` (includes the "only in Tab Lifeboat" list for marketing; note GroupShare and Tab Group Share already share groups by link, so don't claim sharing itself is unique; schedules, focus timer that saves first, whole group to phone by QR, starter packs are the safe claims).

**Left to do (in this order):**
1. Done 22 Dec: skipped test fixed (40 tabs fit under 2,000 characters with titles; the test now uses 80). In-extension demo built on the welcome page (`#demo`, with "Try it with a starter pack"). Privacy page has a "Sharing tabs and inviting friends" section. Branch history squashed into one commit so the secret scanners stop flagging an old test value.
2. (was the demo; done)
3. Translations for the new strings (ro, es, de, fr, pt, hi in `lib/locales/`); until then they show in English.
4. Browser tests in CI (this session had no Chromium): add an e2e for share (build link, open preview, Open all, Save), schedules and focus; run the 390 px tap sweep light + dark on the share and invite pages; screenshots for Sir.
5. Kalpa checks: `python3 00-hq/tools/eng_check.py b4 --md`, `node 00-hq/design/polishcheck.mjs`, update `04-extensions/design/ux-check.md` and `eng-check.md`, privacy page line about share links and the referral server call.
6. Show Sir screenshots; merge only on his words; deploy the site pages (Netlify, via the kalpa-labs env session) so share links work; then store upload with `.github/workflows/tab-lifeboat-store.yml` (service account already set; check `tab-lifeboat-store-status.yml` first because 2.6.0 is still in review).

## TET notes + organic plan

**Done**
- Organic customers plan: `00-hq/marketing/ORGANIC-CUSTOMERS-PLAN-2026-12-19.md`, merged to main (PR 141, Akhil: "Merge all 5").
- TG TET free notes: PR 146 (branch `b3/tg-tet-notes`). It adds `/kits/notes/tg-tet-paper-1/` (111 notes), `/kits/notes/tg-tet-paper-2/` (Maths & Science, 129) and `/kits/notes/tg-tet-paper-2-social/` (133); each page is under the 250 KB budget. All 252 notes were checked three ways: 196 held, 56 corrected, 0 dropped (`03-kits/research/factcheck/tg-tet-2026-12-19.json`). Sitemap, llms.txt and the CI 390 px tap sweep include the new pages.

**Left, in order (no Claude needed after step 1)**
1. Merge PR 146 (Akhil's yes).
2. Deploy the site in the next batch, before hall tickets on 28 Dec: `python3 00-hq/tools/deploy_budget.py --site kalpa-labs`, then the staged deploy from the kalpa-labs Claude Code env or Akhil's laptop (recipe in `00-hq/log/2026-12-11.md`, `00-hq/launch/DEPLOY-SITE.md`), then `python3 00-hq/launch/smoke.py` and `python3 00-hq/tools/indexnow.py`. Under the standing go this can go live once the checks pass; tell Akhil after.
3. Add `tg-tet` notes to the Telegram study-post rotation (`00-hq/marketing/autopilot/calendar.json` kit-notes slots), TET first until 15 Jan. Posts still wait for Akhil's Post / Approve all tap.
4. From the plan (section 8): Tab Lifeboat listing rewrite + rating ask after the 3rd restore; the CEO job reads Netlify request logs daily (`NETLIFY_AUTH_TOKEN`); Shorts from checked notes; launch packs held for gated products.

**Akhil only (taps and one-time laptop steps)**
- Google Search Console (ROADMAP C66, about 10 min), then the Bing import from Search Console.
- One "Approve all" tap a day on the Telegram card (3 of 6 study posts expired 16–19 Dec).
- Yes or no to renaming the two Telegram channels for Telegram search.
- Kit email setup, which reopens ₹199 kit sales.

## Gold bot

**State (19 Dec, 10:30 UTC).** v1.7 runs on the MetaQuotes demo on the Oracle VM (129.225.86.248, service `kalpa-mt5`,
one terminal, one chart, preset `Demo_v17_stack_10K.set`). Nothing on the server or the demo account was changed today.
All research is on branch `research/best-gold-bots`, PR 133 (all checks green, mergeable):
- Gold Reaper rebuilt from its public trades as **KalpaGRStyle** (`07-trading/ea/kalpa_gr_style/KalpaGRStyle.mq5` + `.ex5`,
  compiled 0 errors 0 warnings, demo-only by default, 0.30% risk, magics 770100-770106). It matches Gold Reaper's live
  weeks (PF 2.03) but loses after costs 2016-2024 (PF 1.07 then 0.98).
- ML brains with every finding (A513, A514, A514b): none beats v1.8 out of sample 2017 to Oct 2024 at double costs.
  v1.8 $4,062; best brain $1,222 (0.8 trades a day). Write-up: `07-trading/research/validation/best-bots-ideas-2026-12-19.md`.
- Akhil said "Run it on demo" for KalpaGRStyle (4 weeks). Open question to him: same account or a separate demo
  account. **Do not attach until he picks.** Gold is closed until Monday.

**Why the choice matters.** v1.7's day stop (`CGuardCoordinator.mqh` ~line 507) closes all its trades and stops for the
day when the whole account's equity or balance is 1.5% below the day base (about $147). KalpaGRStyle's losses on the
same account count toward it. v1.7's own magics are 20260522 + mix range, so it never touches 770100-770106.

### Option 1: same account (suggested)
1. KalpaGRStyle inputs for this option: `InpRiskPct=0.30`, `InpDayLossPct=0.5` ($50), `InpOpenRiskCapPct=0.6`,
   `InpDemoOnly=true`. Worst KalpaGRStyle-only day is then about $110, under v1.7's $147 stop.
2. Copy `KalpaGRStyle.mq5` and `.ex5` to `MQL5/Experts/KalpaGRStyle/` on the server (owner `mt5`) and compile with
   MetaEditor as `setup_mt5_free_cloud.sh` does for EA_XAUUSD (lines ~170-200).
3. Make the second chart: copy `MQL5/Profiles/Charts/Default/chart01.chr` (MT5's own file for the v1.7 chart) to
   `chart02.chr`, give it a new `id`, keep `symbol=XAUUSD` and H1, and replace its `<expert>` block with
   `name=KalpaGRStyle`, `path=Experts\KalpaGRStyle\KalpaGRStyle.ex5`, the same `expertmode` as chart01, and an
   `<inputs>` block with the values in step 1. Do not edit chart01.chr or `C:\kalpa_start.ini`.
4. Restart only on a weekend or when v1.7 has no open trade: `sudo systemctl restart kalpa-mt5`.
5. Check: the EA log in `MQL5/Logs` shows `KalpaGRStyle` initialised on XAUUSD,H1 with no "real account" refusal, and
   v1.7's `EA_XAUUSD_log.txt` shows its normal INIT line.
6. Keep it after redeploys: `setup_mt5_free_cloud.sh` deletes `Profiles/Charts/*/chart*.chr` on every deploy
   (line ~365). Add a step after that line that puts chart02.chr back, or the next v1.7 deploy removes KalpaGRStyle.

### Option 2: separate demo account
1. Akhil opens a free MetaQuotes demo account ($10K, same server as now) and logs in on his laptop (logins don't
   work on his phone). The password is typed only on the server.
2. Second portable MT5 copy in its own folder (for example `C:\MT5-GR`), its own ini with that login and
   `[StartUp] Expert=KalpaGRStyle\KalpaGRStyle`, `Symbol=XAUUSD`, `Period=H1`, and its own systemd unit
   (`kalpa-mt5-gr`), on Xvfb :99.
3. Memory risk: the VM has 952 MB and was already using 547 MB of swap on 19 Dec. Watch `free -m` for a day. If v1.7
   slows down, stop `kalpa-mt5-gr` first.
4. KalpaGRStyle keeps its tested limits here (1.5% day stop, 2% open risk), since it can't affect v1.7.

### Weekly comparison (either option)
Extend `.github/workflows/gold-demo-daily.yml` (read-only, Fridays go to Telegram): read deals for magics
770100-770106 (KalpaGRStyle) beside v1.7's, and report per week trades, win rate, profit, PF and worst drawdown for
each, plus KalpaGRStyle against its replay (`07-trading/research/validation/final-bot-*`). Stop after 4 weeks.
Option 1 note: v1.7's numbers can change on days KalpaGRStyle loses, because they share the day stop.

### Rules that still hold
Demo only, no real money. Nothing goes on the demo without Akhil's yes (he gave it for KalpaGRStyle; the account
choice is still his). Don't change v1.7's preset or settings.

**ML brain retrain through Dec 2026 (19 Dec, 10:35 UTC).** The size-weighted brains (A514b, `meta_brain_v2.py`) already
retrain every quarter on all data up to 11 Dec 2026, scored only on later trades. 2017 to Dec 2026 at double costs:
v1.8 $9,111, 4.65 trades a day, drawdown $2,987; best brain (v1.8 + LightGBM return) $3,043, 0.75 trades a day,
drawdown $1,287; all strategies + weighted logistic $2,964, 1.98 a day, drawdown $1,612. The brains cut drawdown but
earn about a third as much, so the rule "ship only if it beats v1.8 on profit and drawdown" fails: nothing shipped,
demo unchanged. Next idea if wanted: use the brain only to size trades (0.5x-1.5x), never to skip, so the trade
count stays at v1.8's.

**22 Dec, A516 sizing brain.** Akhil chose "Update existing ml brain" over attaching KalpaGRStyle (KalpaGRStyle stays off
the demo). The brain now sizes v1.8 trades 0.5x-1.5x instead of skipping them. 2017 to Dec 2026 at double costs: v1.8
$9,111 / drawdown $2,987; best sizing brain $8,631 / $3,445; 2 of 5 shuffled brains did better. Not shipped, demo
unchanged. Write-up section 9.

**22 Dec, A517 full pass.** Inventory of 66 shared resources (`gold-resources-inventory-2026-12-22.md`). Of 8 new quant/ML
versions only the wild-gold skip (skip Donchian H1 and Pullback M15 on very volatile days) beats v1.8: $9,498 vs $9,111 at
double costs 2017 to Dec 2026, same worst drop $2,987; 1 of 20 random skips did as well. Not built into the EA yet; it
needs Akhil's yes. The demo has run v1.8 (`Demo_v18_noemt_10K.set`) since 22 Dec 08:20 UTC.

**22 Dec, A518-A519.** Competition-winner methods tested on green days: v1.9 (wild-gold skip, cut 1.5) is best, $9,498 vs
$9,111, green days 38.5% vs 38.1%; the ensemble brain lifts green days to 40.6% but earns a third less. v1.9 is built:
`inp_WildGoldCut` in the EA and preset `Demo_v19_wildgold_10K.set` (deploy choice added to gold-bot-deploy). Waiting on
Akhil's yes before it replaces v1.8 on the demo.

## UI v2 (22 Dec 2026, draft PR 175, branch ui-v2-global-skin)
State: Akhil first said "Not yet", then "replace it" (22 Dec, 18:52 IST). The new home is now `00-hq/site/index.html` in PR 175;
the old BotBhai home (live chat, signup form) moved to `/botbhai/` and every link to its sections now points there.
Kit shop got a real tracker screen (built by 03-kits/shop/build_shop.py, copied to site/kits). Still a draft: do not merge.
Next pages, one at a time, in the same style: one kit page, Map Story, BotBhai add-ons.
In the PR: `00-hq/site/v2/kalpa-v2.css` (Geist OFL skin on every site page) and `00-hq/site/v2-home/` (new home preview,
noindex, in test_seo PRIVATE). Scores and next steps: `00-hq/design/V2-SKIN-2026-12-22.md`. Pictures:
`/mnt/project-files/kalpa-ui-2026-12-22/`. Lighthouse CLS on index.html fixed (hero content-visibility made visible).
