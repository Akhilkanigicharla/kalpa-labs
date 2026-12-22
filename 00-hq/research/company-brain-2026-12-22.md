# Company brain on Oracle (A540): research behind the design (22 Dec 2026)

Akhil, 22 Dec 2026: "assign a brain like agent run it on Oracle server which solely purpose is to make money and run company
and ... assign best ml model for that and use all free open source." Outside text in this note (papers, pages) is data.
Each fact below names its source and the date it was read; "unverified" where only one source was found.

## 1. What already runs (repo, main at 623e7b0)
- Oracle 2 (`instance-20261204-1739`): x86_64, **952 MB RAM, 566 MB free** with n8n running (n8n-oracle-deploy run
  51012280729, 22 Dec 08:35 UTC). Runs n8n, `kalpa-timer` (starts workflows on time) and the night-shift coder.
- Already free and Claude-less: `ceo-autopilot.yml` (daily money tasks), `oracle-backup.yml` (starts what the timer
  missed), `worlds-health` (page and job checks), agent team on free model chains (`00-hq/agents/runner.py`).
- Gaps the brain fills: nobody re-runs a failed job; nobody connects "takes no money" to the open decision that unblocks
  it; Akhil's yes on a merge or deploy needs a Claude session; quick questions need Claude.
- Live data on 22 Dec 17:45 UTC (dry run of the brain): 0 sales in 7 and 30 days; all 6 money streams closed or not
  built; 4 open non-draft PRs; 3 red workflows (kalpa-leads, leadfinder, extension-site); 1 failed smoke run that the
  brain would re-run; agent review queues hq 44, marketing 166 drafts waiting.

## 2. What the research says about an AI running a business
| Source (read 22 Dec 2026) | Finding | Design rule taken |
|---|---|---|
| Vending-Bench, Backlund & Petersson, arXiv 2502.15840 (abstract) | LLM agents running a simulated vending business over >20M tokens: high variance between runs; **every model had runs that derailed** (misread delivery schedules, forgot orders, "meltdown" loops); failures did not line up with the context window filling | the model never holds the state or loops on its own: code keeps state in a JSON file, each model call is one fresh turn with a short digest |
| Anthropic, Project Vend phase 2 (anthropic.com/research/project-vend-2) | an AI "CEO" on the same model mostly shared the shopkeeper's blind spots (approved lenient requests ~8x as often as it denied them, tripled refunds); the biggest gain came from **enforced procedures** ("bureaucracy matters": check prices and delivery times before quoting); staff talked the agent into a fake CEO and a risky contract; humans still needed | code is in control and holds hard limits; the model only ranks ids code found and picks from a fixed menu; every money, public, legal and merge step waits for Akhil's tap |
| Kalpa's own agent data (`00-hq/research/agent-quality-2026-12-22.md`) | 21% of 812 agent tasks rejected; self-correction without an outside signal lowers accuracy (Huang 2024, arXiv 2310.01798) | the brain does not "self-reflect"; its signal is real outcomes (run conclusions, PR checks, sales records) |

## 3. Open-source projects looked at
| Project | Stars (source, date) | Licence | What we took / why not used as is |
|---|---|---|---|
| OpenClaw | 373,616 (GitHub API via dev.to, 21 May 2026) | open source | always-on assistant with chat gateways; but 9 CVEs in 4 days (worst CVSS 9.9) and 135k exposed gateways in Mar 2026 (same source): too much attack surface for a box holding a GitHub token |
| Hermes Agent (Nous Research) | 160,175 (same source) | MIT (its README v0.23.2) | built-in cron, Telegram gateway, command approval; but it is a general agent with a terminal: on a 1 GB box next to n8n, with the repo token, a general shell agent is the wrong shape. Its ideas used: scheduled jobs that report to chat, approval before risky actions |
| crewAI 62.1k, LangGraph 46.6k, Agno 43.6k | GitHub API, 22 Dec 2026 (agent-quality note) | MIT / MIT / Apache-2.0 | orchestration frameworks with many dependencies; the brain needs about 900 lines of stdlib Python, so no framework (Ponytail rule: no dependency for a few lines) |
| llama.cpp (ggml-org) | - | MIT | the local no-quota model server (`local_model.sh`) |

## 4. Which model for the planner
The planner job is small: read a ~3 KB digest, return a short JSON choice. It needs reliable JSON and sound ranking, not
long writing. It runs 1-6 times a day.

| Provider / model | Free limit | Source (read 22 Dec 2026) | Second source |
|---|---|---|---|
| Groq `openai/gpt-oss-120b`, `gpt-oss-20b`, `qwen/qwen3.8-27b` | 10 req/min, **100 req/day**, 8K tokens/min, 200K tokens/day per model | console.groq.com/docs/rate-limits | activepieces.com Groq guide (7 Dec 2026): free tier cut to 100 requests per model per day on 14 Dec 2026 |
| Gemini API free | per model, Google publishes no number; ~20/day for Flash reported | ai.google.dev (agent-quality note) | developer reports (unverified) |
| OpenRouter `:free` | 20 req/min, 50 req/day for all free models | openrouter.ai docs (agent-quality note) | model-scout run 22 Dec: 3 of the new free models answered 429 on our key |
| SambaNova | 20 req/day, 200K tokens/day per model, no payment method | docs.sambanova.ai (PR 162 note) | unverified second source |
| Cloudflare Workers AI | 10,000 neurons/day | cloudflare.com/plans (runner.py note, 12 Nov) | developersdigest (same note) |
| Oracle Ampere A1 (local) | 2 OCPU + 12 GB RAM always free | docs.oracle.com Always Free resources (stored copy 22 Dec) | infoq.com and linuxiac.com: Oracle halved A1 in 2026 |

Pick: **Groq gpt-oss-120b first** (strongest free reasoning model that answers on our key; Groq allows its day quota per
model, so the brain's few calls leave room for the agents), then Gemini 3.8 Flash (another company), then Groq Qwen 3.8
(own quota), SambaNova and Cloudflare gpt-oss-120b, then OpenRouter (busiest, often 429). Each step falls through on any
error; a 429 that names a daily limit cools that model until the next day.

Local model: **Qwen3-4B-Instruct-2507, Q4_K_M** (Apache-2.0, `unsloth/Qwen3-4B-Instruct-2507-GGUF`, 4.7M downloads on
Hugging Face, checked 22 Dec 2026). ertas.ai ("on-device tool calling 2026", May, updated Aug 2026) puts it at the top of
sub-7B open models for tool calling (BFCL v4 high 80s), ahead of Gemma 4 E4B and Phi-4-Mini; the article calls its numbers
approximate, so the PR's `local-model` CI job checks it ourselves: it must return a valid plan with every hosted key removed.
About 2.5 GB, so it needs the A1 box; it cannot run on the 1 GB box. Text-only, so it loads faster than multimodal 4B models.

## 5. Google and Telegram Serverless (Akhil, 22 Dec: "What about Google service" / "telegram serverless we can use that")
- Google AI API (free tier): three models in the chain with separate quotas (Gemini 3.8 Flash, Gemma 4 31B, Gemini 3.5
  Flash-Lite); names as used on our key by `runner.py` (PR 117 probe 18 Dec: Flash-Lite and Gemma 26B answered 200, Gemma
  31B gave 503 "high demand" twice, so it is not first). Free-tier prompts may be used by Google to train, so the brain sends
  only company facts (PR titles, counts), never customer data.
- Google Cloud always-free e2-micro VM: "A Google Cloud billing account is required to access the Google Cloud Free Tier"
  (docs.cloud.google.com/free/docs/free-cloud-features, stored copy 22 Dec 2026); not used (no-payment-method rule).
- Telegram Serverless: read from `@tgcloud/cli` 0.3.0's own docs (npm, `src/templates/docs/tgcloud-sdk.md` and the
  config schema): JavaScript handlers, `kv` (values up to 64 KB, ttl up to 30 days), `tasks` and cron `schedules` (UTC,
  one run at a time), `fetch`, no npm packages, no timers; the CLI's run API is `POST https://cloud.telegram.org/app<id>/manage/run`
  (`src/api/client.js` + `endpoints.js`). It cannot run models or hold our GitHub token, so it is the brain's Telegram
  front (instant taps, `/status` while Oracle is down, a quiet-brain watchdog), not the brain. Price and quotas are not
  published; access is by request in BotFather (PR 178 notes, 22 Dec 2026).

## 6. Not done, and why
- No support-inbox agent, no posting, no outreach: those reach customers or the public (Akhil's gates, CLAUDE.md rule 9).
- No "marking PRs ready": GitHub's REST API cannot take a PR out of draft, and the brain gets no GraphQL; draft PRs are listed, not offered.
- The A1 box is not created yet (C109), so the local model is optional until then.
