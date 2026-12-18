# MODELS: which AI model does which job (project doc 14, 17 Dec 2026)

All models are free tiers (rule 1). The code is the source of truth; this page says where to look and why, so the list
never drifts from what runs. When a model changes, change the code and add one dated line under "Changes" here.

| Job | Models, first that answers wins | Where it is set |
|---|---|---|
| Agent team drafts (code, reasoning, Telugu/Hindi, copy, review, extract, long, legal, advice) | one best-first chain per job type across OpenRouter free, Groq, Google Gemini and Cloudflare Workers AI | `ROUTES` in `00-hq/agents/runner.py`; evidence `00-hq/research/model-map-2026-12-11.md` |
| Agent judge (Vigil) | a different model family from the writer (judges favour their own family) | `JUDGES` + `FAMILIES` in `00-hq/agents/runner.py` |
| Website chat (kalpalabs.dpdns.org) | Groq gpt-oss-20b, then Groq Qwen, then an OpenRouter free model; fixed "leave your number" reply if all fail | header of `00-hq/site/netlify/functions/chat.mjs` |
| BotBhai replies | the model only picks an intent; prices and slots always come from the business's setup; Groq first, then the Kalpa LLM router | `01-botbhai/botbhai/core/aiask.js`, `core/humanize.js`, `00-hq/llm-router/` |
| Code, tests and checks | Claude build sessions (the model is named in each session; commits carry a Co-Authored-By line) | root `CLAUDE.md` rule 11 (delegate drafts, Claude keeps code) |
| Gold bot | no language model in the trading loop; rules + backtests only | `07-trading/CLAUDE.md` |

Rules: a customer-facing answer never depends on one model (row 112 Failover); a model that sees customer data must be
one whose free terms don't train on prompts, or the data is removed first (`00-hq/research/free-model-pii.md`).

## Changes
- 17 Dec 2026: page created from the code as it stands (runner.py A479/A491 chains of 11-13 Dec).
- 18 Dec 2026 (A500, marketing swarm): `indic` route now starts with Gemini 3.8 Flash, then Gemma 4 31B (IndicQuest v2 Telugu 61.4%, Hindi 66.9%), then Qwen 3.8; evidence `00-hq/marketing/swarm/research/free-models-2026-12-18.md`. Every public post also gets a legal-route review (Vidhi) before Akhil's card.
