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
Waiting on Akhil: name PinVeil (pinveil.com/.in free on 19 Dec), prices (proposed Free / ₹999 / ₹2,999 a month), domain purchase. Next build: cross-device QR pairing (needs a small relay on the free stack, e.g. Supabase Realtime) + server PIN check.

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
