# MODELS: which AI model does which job (project doc 14, 17 Dec 2026)

All models are free tiers (rule 1). The code is the source of truth; this page says where to look and why, so the list
never drifts from what runs. When a model changes, change the code and add one dated line under "Changes" here.

| Job | Models, first that answers wins | Where it is set |
|---|---|---|
| Agent team drafts (code, reasoning, Telugu/Hindi, copy, review, extract, long, legal, advice) | one best-first chain per job type across OpenRouter free, Groq, Google Gemini and Cloudflare Workers AI | `ROUTES` in `00-hq/agents/runner.py`; evidence `00-hq/research/model-map-2026-12-11.md` |
| Agent judge (Vigil) | a different model family from the writer (judges favour their own family) | `JUDGES` + `FAMILIES` in `00-hq/agents/runner.py` |
| Company brain (Oracle): plan / check / ask | plan: Groq Qwen 3.8 27B, gpt-oss-120b, Gemma 4 31B, Gemini 3.8 Flash, Nemotron 3 Ultra, SambaNova, Cloudflare gpt-oss / GLM 4.7, Flash-Lite. check: another family than the planner (Nemotron 3 Ultra first). ask: Gemini 3.8 Flash, Gemma 4 31B, Nemotron 3 Ultra, Flash-Lite, then the rest, Groq last. All end on the local Qwen3-4B (A1 box), then rules | `llm.models` + `llm.routes` in `00-hq/brain/config.json`; evidence `00-hq/brain/README.md` (Models) |
| Website chat (kalpalabs.dpdns.org) | Groq gpt-oss-20b, then Groq Qwen, then an OpenRouter free model; fixed "leave your number" reply if all fail | header of `00-hq/site/netlify/functions/chat.mjs` |
| BotBhai replies | the model only picks an intent; prices and slots always come from the business's setup; Groq first, then the Kalpa LLM router | `01-botbhai/botbhai/core/aiask.js`, `core/humanize.js`, `00-hq/llm-router/` |
| Code, tests and checks | Claude build sessions (the model is named in each session; commits carry a Co-Authored-By line) | root `CLAUDE.md` rule 11 (delegate drafts, Claude keeps code) |
| Outside review of our own work | Google Antigravity on its free plan (a tool Akhil signs in to, never a model feed); free stand-in: GLM-5.3, Gemma 4 31B, Qwen3.8-27B (the first that answers), plus Qwen4-35B-A3B on GitHub with no limit | `00-hq/crew/README.md`, `CHAIN` in `00-hq/crew/standin.py` |
| Hard code jobs from the open work list | Google Antigravity on Akhil's plan, called as a whole agent through its own `agy`, never a model feed; its answers never train a model (Google's terms). No room or signed out: the free builder, then Claude | `00-hq/antigravity/README.md` |
| Gold bot | no language model in the trading loop; rules + backtests only | `07-trading/CLAUDE.md` |

Rules: a customer-facing answer never depends on one model (row 112 Failover); a model that sees customer data must be
one whose free terms don't train on prompts, or the data is removed first (`00-hq/research/free-model-pii.md`).

## Changes
- 24 Dec 2026 (A620, Akhil: "use all the best open source version which beats benchmark in each task"): best open model per task from today's boards, with licence, free host and the gap to closed models: `00-hq/research/model-map-2026-12-24.md`. No live chain changed. New: the stand-in reviewer's chain, GLM-5.3 first (`CHAIN` in `00-hq/crew/standin.py`).
- 17 Dec 2026: page created from the code as it stands (runner.py A479/A491 chains of 11-13 Dec).
- 18 Dec 2026 (A500, marketing swarm): `indic` route now starts with Gemini 3.8 Flash, then Gemma 4 31B (IndicQuest v2 Telugu 61.4%, Hindi 66.9%), then Qwen 3.8; evidence `00-hq/marketing/swarm/research/free-models-2026-12-18.md`. Every public post also gets a legal-route review (Vidhi) before Akhil's card.
- 18 Dec 2026 (A501, marketing team v3): 11 new marketing routes in `runner.py` (`mkt_research`, `mkt_plan`, `mkt_hooks`, `mkt_copy`, `mkt_script`, `mkt_reel`, `mkt_image`, `mkt_outreach`, `telugu`, `hindi`, `mkt_check`), each over 4 providers: Gemini 4 Hydrogen (free since 12 Nov; Arena creative #8) for final copy, reels and Telugu; Gemma 4 31B on the Gemini API for volume; Nemotron 3.5 Super VL (now above Nemotron 3 Ultra on AA v5) for planning and checks; GLM-5.3 (the one Chinese model free on OpenRouter) for scripts and outreach. Hydrogen and Gemma on our key are unverified until `marketing-ml.yml` probes them. Other teams' routes are unchanged. Small CPU models: intfloat/multilingual-e5-small (MIT) for trend relevance; Tula's hook model trained on the Upworthy archive (CC BY 4.0). Evidence: `00-hq/marketing/swarm/research/team-v3-2026-12-18.md`.
- 22 Dec 2026 (A529, PR 162): `reasoning` now starts on Groq Qwen3.8-27B (Apache-2.0; GPQA-Diamond 89.2 vs Nemotron 3 Ultra 87.0, vendor cards) and `code` tries it second; rules + style + COMPANY FACTS now open every writer and judge prompt so Groq/Gemini can cache them; tokens per model are logged and a Groq model is skipped near its 200K tokens/day (Groq rate-limit page, 22 Dec) or after a 429 with a long retry-after. INTELLECT-4 (free on OpenRouter since 19 Dec) answered 429 in the probe, not added. Evidence: `00-hq/research/agent-quality-2026-12-22.md`.
- 23 Dec 2026 (A547, Akhil: "Use multi model company brain"): the brain now has one route per job (plan, check, ask) instead of one chain; the plan checker is never the planner's family; answers read the knowledge base with long-context models first.
- 22 Dec 2026 (A540, company brain): new planner chain above; Groq free is now 100 requests a day per model (console.groq.com rate-limits page + activepieces guide: cut on 14 Dec 2026), 200K tokens a day; the brain uses 2-6 calls a day.
