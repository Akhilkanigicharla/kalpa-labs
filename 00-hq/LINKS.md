# 🔗 Kalpa Labs · every link, labelled

Where each piece of work lives outside this repo. All private to Akhil unless he shares them.

## Claude artifacts (open on phone or laptop)

| Label | What | Link |
|---|---|---|
| 🌳 HQ · Kalpavruksha CEO room | The CEO dashboard: the growing tree (HQ trunk, 7 world branches), quests, XP, agent org, daily reports. Tap **Complete** here | https://claude.ai/artifact/MdD3R2kEYP4qHDXXvbsJF1 |
| 🤖 b1 · BotBhai live demo | Try the salon, gym, coaching and real-estate bots in the browser; smile cards | https://claude.ai/artifact/JYxrRm9PHrw2SCBRFRPjUi |
| 📱 HQ · Client screens | Every screen clients see (BotBhai customer + owner, JobCard, Tab Lifeboat), phone-sized, light + dark. Private; 31 Oct 2026 | https://claude.ai/code/artifact/4e862dbc-5829-416a-9c8f-2cdcf52fbe26 |

All artifacts are listed at https://claude.ai/code/artifacts

## Read the code on your phone (no login)

| Label | What | Link |
|---|---|---|
| 🔎 HQ · Repo in VS Code view | Read-only code browser (github1s, from a reel 12 Nov 2026): add `1s` after `github` in any repo link | https://github1s.com/Akhilkanigicharla/kalpa-labs |

## Telegram (b5 Deals · b3 Kits), made by Akhil 20 Oct 2026

| Label | What | Link |
|---|---|---|
| 📣 Kalpa Deals channel | Private for now (invite link: don't post it publicly until "go") | https://t.me/+Qc0jK015KwE4NzA1 |
| 📈 CEO daily update | n8n workflow JPcvGGcm2hq9VcQr: every day 9 PM IST to Akhil's Telegram via @Kalplabsbot (revenue, website, agents, code) | https://kalpalabs.app.n8n.cloud/workflow/JPcvGGcm2hq9VcQr |
| 🤖 Deals poster bot | @Kalplabsbot, admin of the channel; posts only after secrets + `DEALS_LIVE=go` | https://t.me/Kalplabsbot |

## Claude documents

| Label | What | ID |
|---|---|---|
| 🏰 HQ · 7 Income Streams Plan | The first company plan (superseded by `00-hq/PLAN.md` for numbers) | doc c7d18684-039c-450a-a829-f508a6f6c026 |
| 🤖 b1 · BotBhai Playbook | The four automation setups explained, with architecture diagram | doc 8b2b3023-6e12-4e26-b46b-36f5977d7ff9 |

## Claude scheduled tasks (run in the cloud, nothing on the PC)

| Label | When (IST) | What it does | ID |
|---|---|---|---|
| 🌅 Kalpa Labs · Morning CEO brief | 07:47 daily | Reads the Kingdom, assigns today's quests, push + email | trig_01HgocViToFGTBHpiBoXHSj1 |
| 🌙 Kalpa Labs · Evening check-in | 20:44 daily | Checks today's quests, one next step, push | trig_01CxGpV6Y4rK9nubmXaAV6Cv |
| 🤖 Kalpa Labs · Live robot rooms refresh | every 2 h, 08:41–22:41 | Refreshes the CEO Room robot rooms (Cloudflare D1 kalpa-live) from live_status.py | trig_01WfwjaBCsyg5je2gwquKvdp |
| 🔨 Kalpa Labs · Build sprint | 11:07 and 23:07 daily | Takes the next items from the Agent queue in `ROADMAP.md`, builds, tests, commits, ticks them off, logs to `00-hq/log/` | see `00-hq/log/` |

## Code and cloud accounts (free tiers)

| Label | What | Where |
|---|---|---|
| 💻 Code | This repo (private) | https://github.com/Akhilkanigicharla/kalpa-labs |
| 🌐 Hosting | Netlify team `akhilkanigicharla`, site `kalpa-botbhai` (not deployed yet) | https://app.netlify.com |
| 🗄️ Database | Supabase org "Akhilkanigicharla's Org" (no project yet) | https://supabase.com/dashboard |
| 🔐 Passwords | Bitwarden free vault (business Gmail aakhiil51458@gmail.com) | https://vault.bitwarden.com |

## Company facts

- Kalpa Labs, sole proprietorship, Udyam **UDYAM-TS-02-0382711** (from 11 Oct 2026), Hyderabad.
- Trademark: "KALPA" is registered by others in class 42, so each product carries its own brand. "BOTBHAI": no record found in IP India (checked 12 Oct 2026).

- **Kalpavruksha CEO Room** (agents dashboard, source `00-hq/design/ceo-room-dashboard.html` + `ceo-room-office.js/.css` (live robot office, A137; live n8n sources `kl_tasks`, `kl_queue`): cloud workers, robot office, development, marketing, Kingdom game): https://claude.ai/artifact/CKKijmDLbL6hAkn5BFibpC — roadmap data from `python3 00-hq/tools/roadmap_json.py`
  - 11 Dec 2026: Home opens with **Company right now** (each world: what is live, money received from `00-hq/revenue/received.csv` only, agent jobs in 7 days, your open steps; `00-hq/tools/company_status.py`, live text in `00-hq/status/worlds.json`). Company right now and the robot rooms come from Cloudflare D1 `kalpa-live` (tables company_live, agents_live, runs_live, live_meta), rewritten every 2 h by the "Live robot rooms refresh" routine (`live_status.py --sql`). The other file datasets are rebuilt by `bash 00-hq/tools/ceo_room_refresh.sh OUT` (`live_status.py --files` is a fallback if Cloudflare is ever disconnected). The page itself lives in the artifact's store (files/index.html, office.js, rooms.js, team.js, company.js = `00-hq/design/ceo-room-company.js`); the repo copy of index.html is older.
- **Kalpa Labs HQ office** (canvas office): https://claude.ai/artifact/FFjgEcM3KWhm1DynKEKSTQ — rebuilt 11 Dec from real jobs with `python3 00-hq/tools/hq_office.py 00-hq/design/hq-office-template.html roster.json kl_tasks.json out.html`.

- Supabase **ledger-peaks** (b6, free, Mumbai): https://wnntkohwhhinxrraquxu.supabase.co (made 24 Oct 2026 by Akhil; keys only in secrets)

- **Kalpa Ledger** Google Sheet (C06, business Google account): https://docs.google.com/spreadsheets/d/1a4Fb2HBcezo3uMSX_9rXRwsxBEQMc3dTkE_8jrjh3hM/edit
- Accounts (Akhil, 24 Oct): Kalpa Labs business items live in the separate business Gmail; the dev tools (GitHub, n8n, Supabase, Meta, HF) are on his personal Gmail.

- **Kalpa exam kit shop** (03-kits/shop, served under the company site, Netlify site 187b4397): https://kalpalabs.dpdns.org/kits/ (**public since 5 Dec 2026**, Akhil: "go kits shop" then "yes" to this address; buy buttons say "opens soon" until the Razorpay links are in `03-kits/shop/shop.json`). The separate Netlify site `kalpa-kits` (id 411a80dc) is deployed but behind the team-login gate and unused. **Deploy note:** the live company site is commit 90b0542f (13 Nov) + `kits/`; main has later, undeployed company-site changes (A302, A303, A348, A351) that still need their own "go".
- **Kalpa study tracker** (03-kits/tracker-app, served under the company site, Netlify site 187b4397): https://kalpalabs.dpdns.org/kits/app/ (**live since 6 Dec 2026**, Akhil: "go tracker"; 20 kits whose syllabus is checked against official documents; not indexed, not linked from the shop yet; the 8 unchecked kits (6 AP, RRB NTPC, RRB Group D) are held back). Redeploy: build with `--only` for the checked kits into `kits/app/` of the live site tree, keep the three `/kits/app` header rules in `netlify.toml`.
- **Kalpa Labs company site** (00-hq/site, Netlify site 187b4397): https://kalpalabs.dpdns.org (free DigitalPlat domain, primary since 29 Oct; www redirects; HTTPS live 29 Oct) and https://kalpa-labs.netlify.app (renamed from inquisitive-llama-a4a459 on 24 Oct 2026, Akhil: "rename it"). Live = 18 Oct version; 22 Oct Kalpavruksha version waits for "go".

- **BotBhai language review** Google Sheet (C46, business Gmail): https://docs.google.com/spreadsheets/d/1e93kPkw7YkwWROftY8J-w_Yf5sfewdgdkBWBhXkxQTw/edit

- **Chrome Web Store developer console** (b4, business Gmail): https://chrome.google.com/webstore/devconsole/45a157ac-3127-4bd2-b237-f48721de0874 (made by Akhil 25 Oct 2026)
- **Firefox Add-ons developer profile** (b4): https://addons.mozilla.org/en-US/firefox/user/20271622/ (made by Akhil 25 Oct 2026)

- **YouTube channel** (C53, business Gmail): https://www.youtube.com/@KalpaLabs (made by Akhil 28 Oct 2026)
- **X** (C53): https://x.com/kalpalabs_in · **Reddit** (C53): https://www.reddit.com/user/KalpaLabs/ · **Product Hunt** (C53, personal name): https://www.producthunt.com/@akhilkanigicharla. Made by Akhil 29 Oct 2026. No posts until Akhil says go.

- **Kalpa LLM router** (A120, Render free, sleeps after 15 min idle): https://kalpa-llm-router.onrender.com (dashboard needs the admin login; /v1 needs the unified key). Live 29 Oct 2026; outside test: / 200, /v1/models 401 without key.

- Tab Lifeboat site (live 11 Nov 2026): https://akhilkanigicharla.github.io/kalpa-labs/

- Tab Lifeboat Chrome Web Store item id: kkdmhgljkdoclnifiegbiaklgjmnbfcc (submitted 12 Nov 2026, pending review). Public URL once approved: https://chromewebstore.google.com/detail/kkdmhgljkdoclnifiegbiaklgjmnbfcc
- Chrome Web Store developer dashboard (Akhil only, needs his Google login): https://chrome.google.com/webstore/devconsole/45a157ac-3127-4bd2-b237-f48721de0874
- Scheduled task "Tab Lifeboat store review check" (trig_01AwN4PXbzM725Zh2JRr6LMr): daily 10:41 IST, checks the public listing, updates the site when live, then switches itself off.
- Site redesign directions (Design canvas, private): https://claude.ai/artifact/PXrsYQSYscN2bHdnEra5p1
- Full scan report 12 Nov 2026 (doc): https://claude.ai/artifact/HfGpZPd9EAiC9iGZtRZMZZ
