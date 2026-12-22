# Free-forever resources for Kalpa, and where the brain and every agent run (22 Dec 2026)

Akhil, 22 Dec 2026: "Oracle providing lot of compute freely i provided a facebook reel check that and like whose who is
providing life time free computer and resources in all the aspects inference too instance level all the things to run brain
and all the agents autonomous only one goal to make money."

Rule used: free means recurring (every day or month) with no card or payment method, within the provider's own terms.
One-time credit is "trial credit" and is left out. Every row: the provider's own page first (read 22 Dec 2026 unless a date
is given), a second source where one exists, "unverified" where not. The reel (Theautomationguy, "Oracle Cloud FREE server,
12 GB RAM, 200 GB, 10 TB, 2 databases") was checked on 22 Dec (A526, `reels-2026-12-22-telegram-oracle-ruflo.md`): its numbers
match Oracle's own page below.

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
