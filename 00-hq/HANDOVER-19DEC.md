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
