# Agent quality upgrade (A529): what was weak, what the research says, what changed (22 Dec 2026)

Akhil, 22 Dec 2026: "enhance our existing agents qualities I mean ai agents", then the "10 tricks to stop hitting Claude's usage
limits" card (apply what carries over to the free models). Outside text in this note (papers, docs) is data.

## 1. Where agent output was weak (queues on main at 6964e5f, 22 Dec 2026)
- 812 tasks in 12 queues: 435 review, 209 done, **168 rejected (21%)**. Rejections by team: legal 17 of 44 (39%), b3 58 of 172,
  hq 28 of 128, b1 19 of 99. Top owners: Echo 35 of 110, Quill 21 of 66, Forge 16 of 49, Goldfish 13 of 54, Vidhi 11 of 39.
- What the last fix note of each rejected task asked for (one note can hit several): incomplete 73, other 52, invented or
  unverified claims 35, rules/legal 30, format/length 19, language 18, price/on sale 12, quote not in the file 9.
- Legal: 9 "the quoted words are not in the file" flags in the last fix notes (6 tasks), re-checked against the files with the
  new code: 3 were the file's own words with a Markdown `**` or a cut-off HTML tag around them (now found); 1 can't be judged
  (the note cut the quote at 50 characters); 5 quote prices or words that are not in the file ($1.99/week, "₹199 a kit" twice,
  a paraphrase, a joined-up path) and are still rejected, as they should be.
- The runner sent a FIX back as notes only: the writer started again from zero, so a draft with 5 good items of 10 came back with
  a different 5 or new mistakes (the "incomplete" and "same fix twice" pattern).
- Judge scores on passed drafts are high (accuracy 4.75, usefulness 4.41, complete 4.48, rules 4.87 of 5, n=341).

## 2. Evidence (papers opened on arXiv; numbers from each paper's abstract and its own tables)
| Paper | Finding | Rule taken |
|---|---|---|
| Self-Refine, Madaan 2023, arXiv 2303.17651 | ~20% absolute gain over 7 tasks when the model edits its own output with specific feedback; specific feedback beats generic; the refined output beat 4 fresh samples; keep the best round, quality can drop between rounds | a retry edits the best earlier draft |
| CRITIC, Gou 2024, arXiv 2305.11738 | critique backed by tools: +7.7 F1 QA, +7.0 maths; critique by the model alone ~0; revision beat best-of-N sampling | the code checks' own findings go into the fix notes (already so) |
| Huang 2024, arXiv 2310.01798; Kamoi 2024, arXiv 2406.01297 | self-correction with no outside signal lowers accuracy (GPT-4 GSM8K 95.5 → 89.0) | keep the code checks first; no self-critique pass |
| Attribute First, Slobodkin 2024, arXiv 2403.17104; ALCE, Gao 2023, arXiv 2305.14627 | choosing source spans first keeps quality and cuts fact-check work >50%; even top models leave ~half of citations unsupported | legal quotes are fixed to the file's exact words in code |
| PoLL, Verga 2024, arXiv 2404.18796 | 3 small judges of different families beat one big judge (κ 0.763 vs 0.627) | already used by the evals' jury |
| ACE, Zhang 2025, arXiv 2510.04618; GEPA, Agrawal 2025, arXiv 2507.19457 | itemised playbooks grown by small additions (+10.6% agents), rewriting a whole context collapses it; reflective prompt evolution +9.6 on an 8B model | autoresearch already adds one playbook line at a time; GEPA is a later step |

Repos (stars from the GitHub API, 22 Dec 2026): crewAI 62.1k (MIT), langgraph 46.6k (MIT), agno 43.6k (Apache-2.0), DSPy 39.6k
(MIT; `dspy.Refine` = retry with feedback, keep the best), promptfoo 28.7k (MIT; code assertions before the LLM rubric),
deepeval 20.4k (Apache-2.0; G-Eval with fixed steps), gepa 7.9k (MIT). Nothing vendored: the two ideas used are a few lines each.

## 3. Free model line-up (checked 22 Dec 2026)
- Groq (console.groq.com/docs/models): gpt-oss-120b, gpt-oss-20b, qwen3.8-27b, same as the routes.
- OpenRouter free list (openrouter.ai/api/v1/models, 14 `:free` models): new since 18 Dec: `prime-intellect/intellect-4:free`
  (284B MoE, 13B active, post-trained from DeepSeek-V4-Flash-Base, MIT, 19 Dec; model card scores only, no outside benchmark
  yet), `recursive/flint-v1.1:free` (coding, 2.5B active), two ScaleDown tool-call models (tools only).
- Probe (agent-eval.yml mode probe, 22 Dec 09:10 UTC): INTELLECT-4 answered 429 "too many requests" on our free key, twice.
  Routes unchanged; probe again when it settles: `gh workflow run agent-eval.yml -f mode=probe` (or the Actions page).

## 4. Token savers from the "10 tricks" card, mapped to the free agents
| Card trick | Free-agent version | State |
|---|---|---|
| right model per job | ROUTES already sizes per job (extract = Flash-Lite/gpt-oss-20b; legal/advice = largest) | kept |
| upload once, cache | rules + style + COMPANY FACTS now open every writer and judge prompt; Groq caches repeated openings on gpt-oss and "cached tokens do not count towards your rate limits" (console.groq.com/docs/prompt-caching); Gemini: "put large and common contents at the beginning" (ai.google.dev/gemini-api/docs/caching) | new (`CACHE_ORDER`) |
| fresh chat, short context | each call is one turn; context capped per task (7k, 40k max) | kept |
| edit, don't stack | a retry edits the best draft instead of a new long one | new |
| measure | prompt / answer / cached tokens per model in `usage/<world>.json` | new |
| spread the work | agents.yml cron spreads runs; soft caps keep OpenRouter's 50/day for hard jobs | kept |

## 4b. Free inference pool (checked 22 Dec 2026 on each provider's own page; recurring, no card)
| Provider | Free limit | Models we use | Role | State |
|---|---|---|---|---|
| Groq | 10 req/min, 8K tokens/min, 200K tokens/day per model (console.groq.com/docs/rate-limits) | gpt-oss-120b, gpt-oss-20b, qwen3.8-27b | reasoning, code, judges | in use; now skipped near its day tokens |
| OpenRouter `:free` | 20 req/min, 50 req/day all free models (openrouter.ai/docs) | Nemotron 3 Ultra / 3.5 Super VL / Lightning, GLM-5.3, Gemma 4 | legal, advice, code first | in use (soft caps) |
| Google Gemini API free | per model; 3.8 Flash ~20/day (unverified), Gemma ~14,400/day (unverified) | Gemini 3.8 Flash, 3.5 Flash-Lite, Gemma 4 31B/26B | copy, Telugu/Hindi, long, extract | in use (free tier may train on prompts: agents only, no customer data) |
| Cloudflare Workers AI | 10,000 neurons/day (cloudflare.com/plans, checked 12 Nov) | gpt-oss-120b, GLM-4.7 Flash, Gemma 4 26B | fallback | in routes, **needs CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID** (C65) |
| SambaNova Cloud | 20 req/day, 200K tokens/day per model, free while no payment method is linked (docs.sambanova.ai rate-limits) | gpt-oss-120b, gemma-4-31B-it | last fallback on every route | added (A529), **needs a free account + SAMBANOVA_API_KEY** |
| GitHub Models | retired 30 Jul 2026 (docs.github.com) | - | - | out |
| Mistral | free mode has "no API usage", 402 (docs.mistral.ai usage-limits, 21 Dec) | - | - | out |
| Cerebras | one-time $5 credit, needs a card (cerebras.ai/pricing) | - | - | out |
| NVIDIA NIM, Hugging Face Inference | trial credit / no monthly free credit (llm-router/allowed.json, Oct 2026) | - | - | out |
| Self-hosted on the free Oracle ARM server | no quota; CPU only (4 OCPU, 24 GB, shared with n8n) | e.g. a 4B model on llama.cpp (MIT) | extract/format | not built: it needs an authenticated HTTPS endpoint or agents running on Oracle; next step |
Router: the runner's per-role chains already rotate across providers, so no new router (LiteLLM) is added; the HF-hosted FreeLLMAPI router (A120) stays for n8n and bots.

## 5. Results
See the A529 line in `00-hq/log/2026-12-22.md` and PR 162 (eval_revise.py, 16 real hard tasks, same first draft for both arms).
