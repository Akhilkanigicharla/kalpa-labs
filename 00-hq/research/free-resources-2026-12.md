# Free resources for the Kalpa brain and agents: whole-internet check (22 Dec 2026)

Akhil, 22 Dec 2026: "search for whole internet about free unlimited resources" and "whose who is providing life time free
computer and resources in all the aspects inference too instance level all the things to run brain and all the agents
autonomous only one goal to make money."

**Rule used.** Free = recurring (per minute, day or month), no card or paid plan, one account only (no farming quota with
extra accounts or projects), and the provider's terms allow business use. One-time credit is "trial only" and left out.
**Nothing is unlimited:** every row gives the real limit. Each row names the provider's own page first, then a second
source; "unverified" where no second source was found. Pages were read on 22 Dec 2026 unless a date is given; a few came
from the fetch service's stored copy and carry that copy's date. github.com and Firecrawl were not reachable from the
research sandbox, so the cheahjs list was read from its Gitee mirror (June 2026 snapshot) and every row was re-checked on
the provider's page.

This builds on, and does not repeat, `00-hq/research/free-resources-map-2026-12-22.md` (PR 184: Oracle allowance and where
each piece runs) and `00-hq/research/agent-quality-2026-12-22.md` (PR 162: model choice per agent). The Facebook reel
(Oracle Cloud free server, 12 GB RAM, 200 GB, 10 TB) was checked on 22 Dec in `reels-2026-12-22-telegram-oracle-ruflo.md`;
its numbers match Oracle's page.

## 0. What changed this month (act on these)

| Change | Effect on Kalpa | Source |
|---|---|---|
| **Groq cut its free tier to 10 requests/min, 100/day, 200K tokens/day per model** (was 30/min, 1,000/day) | Groq gives about 300 calls a day over 3 chat models, not 3,000. PR 162's comment said "1,000 calls a day"; corrected in this PR | console.groq.com/docs/rate-limits; luciqa.com (15 Dec); vaaya.ai (19 Dec) |
| **GitHub's terms limit what Actions runners may do**: not "any other activity unrelated to the production, testing, deployment, or publication of the software project", and "don't use Actions as … part of a serverless application" (Codespaces has the same clause) | Running money-making agents round the clock on Actions risks the account. Keep Actions for builds, tests, deploys and short scheduled jobs; move the always-on brain and agent loop to the Oracle A1 | docs.github.com Additional Product Terms (stored copy 5 Nov 2026); free-for-dev |
| **SambaNova's free tier is unclear**: its rate-limit doc lists a no-payment-method tier (20/day per model), but its plans page says "Add a payment method and purchase credits to run your first requests", and the no-card $5 grant ended 14 Aug 2026 | Try the key once; if it asks for a card, skip it. Main's agents.yml notes (24 Dec) that SambaNova needs a card since August | docs.sambanova.ai rate-limits; cloud.sambanova.ai/plans; usagepricing.com |
| **WhatsApp Cloud API service messages are paid from 1 Oct 2026**; accounts with no payment method had them stopped | WhatsApp is no longer a free channel. Telegram bots stay free | Meta developer pricing page (non-template messages); Vonage support; Alibaba Cloud notice |
| **Gemini API no longer publishes free limits** (shown only in AI Studio, per project); 2.5 Pro/Flash retired 1 Dec 2026; free-tier prompts are used to improve Google products; free tier not allowed for apps serving EEA, UK or Swiss users | Never send customer data to the free Gemini tier; a worldwide customer feature can't rely on it for EU/UK buyers | ai.google.dev pricing + rate-limits (updated 28 Oct 2026); agentdeals.dev (21 Dec) |
| Shutting down: **Deno Deploy** (about six months after 9 Oct 2026), **Val Town** (10 Jan 2027), **Zeabur** (31 Dec 2026). Gone: Glitch hosting, CockroachDB free tier (now a 30-day trial), Koyeb free (card + $29 hold), Fly.io free | Build nothing on them | deno.com/blog/cloudflare; val.town pricing; Zeabur blog + BleepingComputer; Koyeb FAQ; fly.io docs |
| **Cloudflare free plan terms**: may not "process or collect personal or business credit card information" on a free-plan property | Keep checkout on Razorpay/PayPal's own pages if a site moves to Cloudflare | Cloudflare Self-Serve Terms 2.2.1(h) |

## 1. Ranked: what to add (best value first)

Ranking = free capacity added × how directly it helps sell × how solid the limit is.

| # | Resource | What it adds | Real limit | Card? | Status for Kalpa | Secret / variable | Sources |
|---|---|---|---|---|---|---|---|
| 1 | **Oracle Always Free Ampere A1** + a local model (llama.cpp) | An always-on home for the brain and agent loop, plus a model with **no daily quota** | 2 OCPU + 12 GB RAM (1,500 OCPU-h + 9,000 GB-h a month); reclaimed if idle 7 days (95th-pct CPU, network and memory all < 20%) | Already on file | **Unused.** Create it (PR 184 steps) | `BRAIN_HOST` (variable) | docs.oracle.com FreeTier resourceref; oracle.com/cloud/free; free-for-dev |
| 2 | **Z.ai GLM-4.7-Flash / GLM-4.5-Flash** (direct API) | A new free model pool, Chinese open model, 128K context | Pricing page: "Free" input and output, no limit stated; third party: about 1 request/second and about 1,000/day | No ("account required, no card") | A council judge since 24 Dec; this PR adds it as a drafting fallback on every route | `ZAI_API_KEY` | docs.z.ai/guides/overview/pricing; free-llm.com/api/z-ai (Dec 2026); klymentiev.com live test 21 Dec |
| 3 | **Cloudflare Workers AI** | Text **and** media from one pool: Gemma 4 26B, GLM-4.7-Flash, Qwen3-30B, gpt-oss-120b, FLUX image, MeloTTS voice, Whisper | 10,000 neurons/day, resets 00:00 UTC; 300 text requests/min | No | Wired in PR 162; key refused earlier, new token needed | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | developers.cloudflare.com/workers-ai/platform/pricing (updated 14 Dec 2026) + limits; klymentiev.com live test |
| 4 | **Resend** (transactional email) | Kit delivery and receipts from Kalpa's own domain, without the Gmail 100-recipient cap | 3,000 emails/month, 100/day, 3 domains | No | New. Not wired (kit mailer is Apps Script today) | `RESEND_API_KEY` | resend.com/pricing; free-for-dev |
| 5 | **Gemini Flash-Lite + Gemma 4** on the existing key | The biggest pool for drafts | Flash-Lite about 15/min and 500/day; Gemma about 30/min and 14,400/day (June 2026 figure, unverified now); 3.x Flash about 20/day | No | In use. Internal drafts only (trains on prompts) | `GEMINI_API_KEY` (set) | ai.google.dev; agentdeals.dev; klymentiev.com |
| 6 | **Oracle extras on the same account** | Databases, files and email with no new sign-up | 2 Autonomous DBs (20 GB each), Object Storage 20 GB + 50k requests/month, NoSQL, Email Delivery 100/day (3,000/month, needs a verified domain), 10 TB/month egress | Already on file | Unused | none yet | Oracle resourceref; blogs.oracle.com/apex free OCI email (13 Jun 2025); Oracle email FAQ (gives a different 200/24 h figure: partly verified) |
| 7 | **Telegram Bot API** | Free alerts, Merge/Skip taps, customer chat | Free; about 1 msg/s per chat, 20/min in groups, about 30/s broadcast | No | In use (brain, alerts) | `BRAIN_BOT_TOKEN` | core.telegram.org/bots/faq |
| 8 | **UptimeRobot** + **Healthchecks.io** | Outside checks that the shop, checkout and brain are up, with Telegram alerts | UptimeRobot 50 monitors at 5 min ("personal and commercial"); Healthchecks 20 jobs | No | New | optional `UPTIMEROBOT_API_KEY` | uptimerobot.com/pricing; healthchecks.io/pricing; free-for-dev |
| 9 | **cron-job.org** | A reliable every-minute trigger that doesn't depend on GitHub's late schedules | "up to once per minute", donation-funded | No | New, optional | none | cron-job.org; free-for-dev |
| 10 | **Kaggle notebooks** | Weekly GPU for batch jobs (fine-tuning the gold-bot ML model, bulk image or voice jobs) | about 30 GPU h/week, 12 h sessions; phone verification | No | New, run by hand | `KAGGLE_USERNAME`, `KAGGLE_KEY` | free-for-dev; aiagentskit.com (19 Dec). Kaggle's own docs page did not render: unverified |

Next in line (solid but lower value for selling today): **Brevo** 300 emails/day with a "Sent with Brevo" footer
(help.brevo.com) as email overflow; **Mailjet** 200/day, 6,000/month with logo (mailjet.com/pricing); **Turso** 5 GB SQLite,
500M reads/month (turso.tech/pricing); **Neon** Postgres 1 GB/project, sleeps after 5 min (neon.com/pricing); **Upstash**
Redis 500K commands/month, QStash 1,000 messages/day; **Inngest** 50k executions; **Trigger.dev** $5/month credit;
**Grafana Cloud** (10k series, 50 GB logs, 14 days) and **Sentry** (5,000 errors) for monitoring; **Backblaze B2** 10 GB for
backups; **OpenRouter :free** 50 requests/day in total (already used; free list now GLM-5.3, Nemotron 3.5, Gemma 4).

## 2. What each adds per day (from the stated limits only)

| Pool | Calls a day | How worked out |
|---|---|---|
| Groq (3 chat models) | about 300 | 100/day × 3, each capped at 200K tokens |
| Gemini key | about 520, plus Gemma if its 14,400/day still holds | 20 (Flash) + 500 (Flash-Lite) |
| OpenRouter :free | 50 | one shared quota |
| **Z.ai (new)** | **about 1,000** | third-party figure, one at a time |
| **Cloudflare (new key)** | **about 400–500** text calls | 10,000 neurons ÷ about 20–24 neurons per 1,000-in/500-out call on Qwen3-30B, Gemma 4 26B or GLM-4.7-Flash |
| SambaNova (if no card) | 40 | 20/day × 2 models |
| **Local model on the A1 (new)** | **roughly 500–850** | estimate only: 500-token answers at about 3 tok/s (9B) to 5 tok/s (4B) on 2 Arm cores, one at a time, 24 h. Not measured on the A1 |
| **Total** | **about 2,800–3,300 a day**, versus about 870 today | |

Cloudflare's same 10,000 neurons can instead buy about 170 FLUX-schnell 1024×1024 images, about 530 minutes of MeloTTS
speech, or about 240 minutes of Whisper transcription a day (neuron prices on the Workers AI pricing page; my arithmetic).

## 3. Models that fit the 12 GB A1 (self-hosted, no quota)

| Model | Q4_K_M file | Fits with 4–8K context | Licence |
|---|---|---|---|
| **Qwen3.5-9B** | 5.68 GB | yes, about 4–5 GB spare | Apache-2.0 |
| Qwen3.5-4B | 2.74 GB | yes | Apache-2.0 |
| Gemma 4 E4B-it | 4.98 GB | yes (also takes audio and images) | Apache-2.0 |
| Qwen3-4B-Instruct-2507 (PR 184's choice) | 2.50 GB | yes | Apache-2.0 |
| Granite 4.2 8B / 3B | 5.35 / 2.24 GB | yes | Apache-2.0 |
| Phi-4-mini-instruct | 2.49 GB | yes | MIT |
| Gemma 4 26B-A4B, Qwen3.6-35B-A3B | 16.9 / 22.1 GB | **no** (use Gemma 4 26B free on Cloudflare instead) | Apache-2.0 |

Sizes from the Hugging Face model files; licences from the official repos. Speech and search on the same box:
whisper.cpp (MIT; large-v3-turbo q5_0 574 MB), Kokoro-82M TTS (Apache-2.0), embeddings nomic-embed-text-v1.5 or bge-m3.
Avoid Piper's maintained build (GPL-3.0, and some voices bar commercial use). Speed: no published 2-core A1 figure; Pi 5
4-core runs Llama 3.2 3B at 4.88 tok/s (Jeff Geerling), so expect roughly 4–8 tok/s for 3–4B and 2–4 tok/s for 8–9B
(estimate). Build llama.cpp with `GGML_CPU_KLEIDIAI=ON` on Arm (llama.cpp build.md).

## 4. Checked and left out

| Provider | Why | Source |
|---|---|---|
| Cohere | trial keys "not permitted … for production or commercial purposes" | cohere.com/pricing; docs.cohere.com rate-limits |
| Vercel Hobby and AI Gateway's $5/month | Hobby terms: "personal or non-commercial use" only | vercel.com/terms |
| NVIDIA NIM, Mistral, Cerebras, GitHub Models, Hugging Face | prototyping only / 402 on free / trial with card / retired 30 Jul 2026 / no free credits | klymentiev.com; vaaya.ai; github.blog |
| Ollama Cloud | "a small amount of monthly usage", no figure | ollama.com/pricing + blog (31 Aug 2026) |
| Pollinations | anonymous access removed; limits and commercial terms not published | agentdeals.dev (16 Dec) |
| OVHcloud AI Endpoints | anonymous 2 requests/min per IP per model; product page says not free indefinitely | docs.ovhcloud.com (10 Nov 2026) |
| SiliconFlow, Zhipu bigmodel.cn, Baidu, Tencent, iFlytek, Volcengine | free models only on China sites that need Chinese phone and ID verification | siliconflow.com pricing; yangmao.ai (Apr 2026, unverified) |
| Together, Chutes, DeepSeek, Kimi, Alibaba Model Studio, Fireworks, Nebius, Novita, Hyperbolic, Scaleway | paid, or one-time trial credit | provider pages; cheahjs list |
| Together free FLUX | removed 23 Dec 2025 | docs.together.ai deprecations |
| Gemini image, Imagen, Veo, Lyria | not on the free tier | ai.google.dev pricing |
| Google Cloud e2-micro, AWS, Azure, IBM | billing account / card / 6–12 months only | provider pages |
| Render free | "Do not use them for production"; sleeps after 15 min; Postgres deleted after 30 days | render.com/docs/free |
| Railway free | $5/month, sleeps after 5–10 min idle | docs.railway.com |
| Colab | bans web services and unattended use | Colab FAQ |
| GitLab.com runners | card required | docs.gitlab.com |
| MailerSend, ZeptoMail | card required / one-time credit | provider pricing pages |
| Cloudflare R2 | free 10 GB but enabling it asks for a payment method | Cloudflare R2 docs; Sept 2025 incident note |

## 5. Lists to keep watching
ripienaar/free-for-dev (about 142.5k stars) and cheahjs/free-llm-api-resources (about 29.4k stars, star-history 22 Dec).
`model-scout.yml` already lists each provider's models weekly; this PR adds Z.ai to it.

## Changes in this PR (A530; re-applied on 31 Dec 2026 to the rewritten main)
- `00-hq/agents/runner.py`: `ZAI_FLASH` (the same tuple as `judge_council.ZAI`, glm-4.7-flash on api.z.ai) as a drafting
  fallback before SambaNova on the 20 routes that end in the local model; skipped while `ZAI_API_KEY` is empty.
- `.github/workflows/agents.yml`, `agent-eval.yml`, `model-scout.yml`: pass `ZAI_API_KEY`.
- `00-hq/agents/model_scout.py`: lists Z.ai's models.
