# Free-forever resources for Kalpa, and where the brain and every agent run (22 Dec 2026)

Akhil, 22 Dec 2026: "Oracle providing lot of compute freely i provided a facebook reel check that and like whose who is
providing life time free computer and resources in all the aspects inference too instance level all the things to run brain
and all the agents autonomous only one goal to make money."

Rule used: free means recurring (every day or month) with no card or payment method, within the provider's own terms.
One-time credit is "trial credit" and is left out. Every row: the provider's own page first (read 22 Dec 2026 unless a date
is given), a second source where one exists, "unverified" where not. The reel (Theautomationguy, "Oracle Cloud FREE server,
12 GB RAM, 200 GB, 10 TB, 2 databases") was checked on 22 Dec (A526, `reels-2026-12-22-telegram-oracle-ruflo.md`): its numbers
match Oracle's own page below.

## 0. Re-check on 23 Dec 2026 (A600): what changed, and how the brain's jobs are spread

Akhil, 23 Dec 2026: "what are the other ways we can provide free compute to company so that company can run under brain and
also set up brain properly". Every row below was read on the provider's own page on 23 Dec 2026 and cross-checked with two
outside sources (dates in brackets); "unverified" where only one was found. Models in detail: `free-resources-2026-12.md`
(PR 186). Rule unchanged: recurring, no card (or Oracle's card that Always Free never charges), business use allowed.

### Hosts
| Option | Free limit today | Catch | Fits | Verdict |
|---|---|---|---|---|
| Oracle Always Free | A1 2 OCPU + 12 GB (halved 15 Jun 2026); 2 × E2.1.Micro 1 GB | A1 often "out of capacity" (C109 failed); idle reclaim after 7 days under 20%; Pay As You Go upgrade keeps Always Free free and opens capacity, but puts the card on usage billing (Akhil's choice) | the always-on brain process | **USE** (docs.oracle.com resourceref; InfoQ 3 Jul; terminalbytes 26 Jun) |
| Cloudflare Workers + D1 | 100k requests/day, 10 ms CPU (waiting on fetch/D1 not counted), 50 subrequests, **5 cron triggers, none in use**; D1 5M reads + 100k writes/day, 5 GB | 10 ms CPU rules out heavy parsing | heartbeat, watchdog, off-box state, webhook front | **USE, built today** (developers.cloudflare.com limits + pricing; activepieces 10 Nov; snapdeploy Sep) |
| GitHub Actions (public repo) | unlimited standard runners, 6 h a job, 20 at once | terms (27 Aug 2026): not "part of a serverless application" or work "unrelated to the production, testing, deployment, or publication of the software project"; schedules run late (2-8 h seen); off after 60 days idle | builds, tests, deploys, the brain's knowledge-base build, backtests | **USE for software jobs only** (docs.github.com terms + limits; dev.to Nov; TheVerdict 1 Dec) |
| GitHub Codespaces | 120 core-h + 15 GB a month | development and testing only | none for the brain | NO |
| Supabase | 2 projects, 500 MB Postgres, 500k Edge Function calls | paused after 7 days without activity | optional shared Postgres, kept awake by a daily call | MAYBE, not needed yet (supabase.com/pricing; dev.to; runhooks) |
| Netlify | 300 credits/month, never charged; scheduled + background functions included | the whole site pauses at 0 credits, and deploys use credits | nothing new: the shop's credits matter more | NO for the brain (docs.netlify.com 22 Dec; netlify.com/pricing; snapdeploy) |
| Google Cloud e2-micro / Cloud Run | 1 e2-micro; 2M Cloud Run requests | billing account required; external IPv4 about $3.65/month (one source) | none | NO |
| Hugging Face Spaces | CPU Basic free | new Gradio/Docker Spaces need PRO; only static Spaces free; ZeroGPU 5 min/day | none for the brain | NO (HF docs; HF forum 23 Oct; snapdeploy) |
| Render | 750 h, sleeps after 15 min; cron jobs not free | "not for production" | router only (unchanged) | NO for the brain |
| Fly.io | new Free plan (23 Nov 2026) $5/month | **card required**, moves to pay-as-you-go above $5 | none | NO (fly.io changelog; srvrlss 24 Nov; snapdeploy 3 Dec) |
| Northflank | 2 services + 2 cron jobs, always on | card required | none under the rule | NO |
| Koyeb, Railway, PythonAnywhere, Alwaysdata, Back4app | sleep, no cron, no scheduled tasks for new accounts, or commercial use banned | | none | NO |
| Val Town / Deno Deploy | read-only since 10 Dec, shuts **10 Jan 2027** / shuts about Apr 2027 | | nothing to build there | NO |
| cron-job.org | unlimited jobs, every minute, no card | 30 s timeout | outside pinger if GitHub cron is late | MAYBE (freetier.co only: unverified) |

### Models (changes since 22 Dec, details in PR 186)
| Pool | Today | Use |
|---|---|---|
| **Gemini API: Gemma 4** | 30/min, **14,400/day**, the largest free pool anywhere; trains on prompts outside EEA/UK | agent drafts (no customer data) |
| Gemini Flash / Flash-Lite | 20/day / 500/day | brain answers, routing |
| Groq | 100/day per model (3 chat models), 8K tokens/min; no training | brain plan and checks |
| Cloudflare Workers AI | 10,000 neurons/day; Kimi, GLM-5.x, DeepSeek V4 moved to paid on 14 Dec | overflow, embeddings |
| Z.ai GLM Flash | free, about 1,000/day (unverified) | fallback (PR 186) |
| OpenRouter :free | 50/day in total | last hosted fallback |
| **Now paid or gone:** Mistral (free keys get 402), Hugging Face inference ($0 for free accounts since about 15 Oct), Cerebras (card for a 30-day $5), SambaNova (new accounts told to buy credits), Ollama Cloud, Chutes, GitHub Models | | removed from plans |
| Kaggle 30 GPU h/week | terms say non-commercial (one source) | not used until read in full |

### The spread (pick)
| Brain job | Main | Fallback |
|---|---|---|
| Always-on brain (heal, plan, chat) | Oracle n8n box today; Oracle A1 once created | brain-watch alerts Akhil within about 45 min; `beat.py restore` moves its state to any new box |
| Heartbeat, quiet-brain alert, off-box state | **Cloudflare Worker `kalpa-brain-watch` + D1 `kalpa-brain`** (PR for A600) | Telegram Serverless front (PR 178) |
| Knowledge base, tests, deploys, backtests | GitHub Actions (software jobs, within the terms) | the A1 when created |
| Planning and checking calls | Groq → Gemini → Workers AI → Z.ai → OpenRouter (PR 217 routes) | local Qwen3-4B on the A1 |
| Agent drafts | Gemma 4 on the Gemini key (14,400/day) | Workers AI, Z.ai, local model |
| Backups | D1 state copy (now); repo `brain-kb` branch (PR 217) | Oracle Object Storage 20 GB (unused) |

## 1. Oracle Always Free: what Kalpa uses and what is left
Oracle's page (docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm), second sources infoq.com and linuxiac.com
(A1 halved in 2026). Oracle asked for a card at sign-up (already done in 2026; Always Free itself charges nothing).

| Always Free resource | Allowance | Kalpa uses today (read from deploy logs, 22 Dec) | Left |
|---|---|---|---|
| AMD VM.Standard.E2.1.Micro (1/8 OCPU, 1 GB) | 2 VMs | **2**: gold bot (x86_64, 952 MB, 48 GB disk, 28% used) and n8n box (x86_64, 952 MB, 566 MB free) | 0 |
| **Ampere A1 (Arm)** | **2 OCPU + 12 GB RAM** (1,500 OCPU-h + 9,000 GB-h a month) | **none** (C109 not done) | **all of it** |
| Block volume (boot + data) | 200 GB, 5 backups | about 2 × 48 GB boot disks (gold box measured 48 GB; the n8n box assumed the same default) | about 100 GB |
| Object Storage | 20 GB + 50,000 requests a month | none | 20 GB |
| Autonomous Database | 2 × (1 OCPU, 20 GB, 20 sessions) | none | 2 |
| NoSQL | 133M reads + 133M writes a month, 3 tables × 25 GB | none | all |
| MySQL HeatWave | 1 DB system, 50 GB | none | 1 |
| Outbound data | 10 TB a month | small | almost all |
| Email Delivery | 3,000 emails a month (needs a verified sending domain) | none | all |
| Notifications / Monitoring / Vault | 1M HTTPS + 1,000 email notifications; 150 vault secrets | none | all |

Catches (same page): an instance is "idle" and may be reclaimed if, over 7 days, 95th-percentile CPU < 20%, network < 20%,
and (A1 only) memory < 20%. A1 capacity in a region is often "out of capacity" at creation; a retry is normal (A374 notes).

**The big unused piece is the A1: 2 Arm cores and 12 GB, 12 times the RAM of each server Kalpa runs today.** A local 4B model
held in memory (about 3-4 GB) also keeps A1 memory above the 20% idle line.

## 2. Free model inference (no card)
From `00-hq/research/agent-quality-2026-12-22.md` (provider pages read 22 Dec) and this thread's checks.
| Provider | Free limit | Card? | Used by |
|---|---|---|---|
| Groq | 100 requests + 200K tokens a day **per model**, 8K tokens/min (console.groq.com/docs/rate-limits; activepieces: cut to 100/day on 14 Dec 2026) | No | agents, brain (gpt-oss-120b planned the brain's day in the PR 184 check) |
| Google AI (Gemini API free tier) | per model, unpublished (about 20/day reported for Flash, much more for Gemma) | No | agents, brain (Gemini 3.8 Flash, Gemma 4 31B, Flash-Lite); free-tier prompts may train Google's models, so no customer data |
| OpenRouter `:free` | 50 requests/day for all free models together, 20/min | No | agents (often 429) |
| SambaNova | 20 requests + 200K tokens a day per model | No (free while no payment method) | not set: needs `SAMBANOVA_API_KEY` |
| Cloudflare Workers AI | 10,000 neurons a day | No | not set: needs `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID` |
| **Self-hosted on the A1** | no quota; CPU speed only | No | brain fallback; agents' `KL_LOCAL_URL` (PR 162) can point at it |
Proof on a 4-core GitHub runner (PR 184, 22 Dec): Qwen3-4B-Instruct-2507 Q4_K_M made a valid brain plan in 72 seconds with no hosted keys. The A1's 2 Arm cores will be slower (not measured yet).

## 3. Other always-free services (no card) that fit
Checked by a research pass on 22 Dec 2026, provider page + second source each.
| Need | Service | Free limit | Catch |
|---|---|---|---|
| Cron and small jobs | **GitHub Actions** (public repo) | standard runners with no minute cap, 6 h a job, 20 jobs at once | schedules can run late; turned off after 60 days with no repo activity; code is public (docs.github.com) |
| Cron + webhooks | Cloudflare Workers | 100,000 requests/day, 10 ms CPU a run, **5 cron triggers per account** | developers.cloudflare.com/workers/platform/limits |
| Queue | Cloudflare Queues | 10,000 operations/day | on the free plan since 4 Feb 2026; messages kept 24 h |
| SQLite store | Cloudflare D1 (already used for the live rooms) | 5 GB, 5M reads + 100k writes a day | daily caps |
| SQLite store | Turso | 5 GB, 500M reads + 10M writes a month | second source missing (unverified) |
| Postgres | Neon | 1 GB per project, 20 GB account | compute sleeps after 5 min, wakes on the next query |
| Files / backups | Backblaze B2 | 10 GB | sign-up page says no card |
| Telegram front | Telegram Serverless | not published; called free by Durov (2 Dec 2026) | access by request in BotFather; no packages |
| Mail | Google Apps Script (support Gmail) | 100 recipients/day, 20,000 fetches/day, 90 min of trigger time/day | already the kit mailer (`03-kits/delivery.md`) |

## 4. Not usable under Kalpa's rule (and why)
Google Cloud e2-micro: "a billing account is required" (Google's page). AWS: new free plan closes after 6 months. Azure: VM
free for 12 months only, card needed. IBM: payment details up front. Vercel Hobby: terms allow "only personal or
non-commercial use". Hugging Face free CPU Spaces: new Docker/Gradio Spaces now need a paid plan (HF forum, Jul-Sep 2026).
Colab and Kaggle: notebooks only, web services not allowed (Colab FAQ). Render free: sleeps after 15 min, free Postgres
deleted after 30 days. Fly.io: new $5/month plan (23 Nov 2026) probably needs a card (unverified). Koyeb free instance:
sleeps after 1 h without traffic.

## 5. Where everything runs (the plan)
| Piece | Runs on | Why |
|---|---|---|
| **Brain** (heal, agent check, plan, money push, Telegram) | Oracle **A1** once created; until then the n8n box (40 MB) | always on, no sleep; on A1 it sits next to the local model |
| **Local model** (Qwen3-4B, no quota) | Oracle **A1** (`local_model.sh install`, 127.0.0.1 only) | the only card-free place that can keep a model in memory 24/7 |
| **Agent teams** (22 agents, drafts) | GitHub Actions as today (free, parallel per world); later also a timer on the A1 that uses the local model when hosted quotas run out | GitHub runners are free and parallel; the A1 adds unlimited fallback drafts |
| On-time clock, n8n, night-shift coder | Oracle n8n box (unchanged) | already working |
| Gold bot | Oracle gold box (unchanged, never touched by the brain) | demo trading only |
| Websites, checkout, kit email | Netlify + Razorpay + Apps Script (unchanged) | already working |
| Taps and /status while Oracle is down | Telegram Serverless front (`00-hq/brain/serverless`) | answers at once, watchdog alerts |
| Backups of brain state | Oracle Object Storage (20 GB) or Backblaze B2 (10 GB) | later, not built |

**What Akhil sets up (laptop):**
1. Oracle Console → Create instance → Ampere **VM.Standard.A1.Flex, 2 OCPU, 12 GB**, Ubuntu 24.04 (aarch64), boot volume
   **100 GB**, the same SSH key as the other two. If it says "out of capacity", try again later or another availability domain.
2. GitHub → Settings → Secrets and variables → Actions → **Variables** → `BRAIN_HOST` = the A1's public IP.
3. Actions → **brain** → Run workflow → `install`, then once more with `local-model` (builds llama.cpp and loads the model,
   about 20-40 min). The install stops the old copy on the n8n box so only one brain runs.
Optional, more free model room: `SAMBANOVA_API_KEY`; `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`.
