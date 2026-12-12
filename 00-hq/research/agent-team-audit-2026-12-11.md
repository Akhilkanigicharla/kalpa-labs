# Agent team audit (A479, 11 Dec 2026)

Akhil, 10 Dec 2026: "Does we have all the team we need ... every agent needs to be professional worldclass enterprise level and
open source ... more productive", then "use best ai models for each task" and "run agents on open router use best open source
models based on the task". Data below is from the repo on 11 Dec (00-hq/tasks/*.json, 00-hq/knowledge, registry.js), the
GitHub Actions eval run, and the sources named. Model choices: `model-map-2026-12-11.md`.

## 1. What the team really is

- `registry.js` lists 321 agent specs (326 after this change). Only **27 owners** have ever done a job in the task queues.
- Jobs so far: **384** (129 accepted by a human, 170 waiting for review, **85 rejected = 22%**).
- First-try pass: **39%** of finished jobs; about **4.9 model calls** per accepted draft (draft + judge, retries included).
- Worst reject rates (8+ jobs): Lifeboat 46%, Forge 33%, Vigil 28%, Quill 27%, Echo 22%.
- Claim check in code (`facts_check.py`) over the 286 saved drafts: 9 flagged (3.1%). 4 of them were already marked done,
  e.g. K062 still has a "₹[PRICE]" blank and K122 invents offer prices (₹1,500 / ₹10,000 / ₹3,000).

## 2. Roles: a real company vs Kalpa's running agents

| Function | Before (running) | Now |
|---|---|---|
| Sales / outreach | Doot (drafts), Scout (research) | have |
| Marketing content | Kavi, Echo, Deals, Reel, Lifeboat | have |
| SEO | Sutra | have |
| Support / FAQ | Sahaya, Chitti (site chat) | have |
| Analytics | Ganaka (Saturday scorecard) | have |
| Strategy / mentor | Guru (Sunday) | have |
| QA / truth check | Vigil, Guard, Goldfish | upgraded: claim check in code + scored judge from another model family |
| Finance / bookkeeping | missing (Ledger is the b6 product, not the books) | **added: Nidhi**, Monday books from received.csv + deploys.csv |
| Legal / compliance check | missing (registry had a monthly calendar spec only) | **added: Nyaya**, Wednesday check of the live site + privacy notice |
| Product manager | missing (specs only) | **added: Disha**, Sunday plan: 5 agent items + Akhil's 3 steps |
| Code security review | missing (Guard checks claims, not code) | **added: Probe**, Thursday review of the site chat function |
| Editor (review pile) | missing | **added: Sampadak** (code), ranks the pile into `00-hq/knowledge/REVIEW-QUEUE.md` after every run |
| Ops / uptime | heartbeat.yml (code) | have |
| Customer success | not needed until the first paying client | later |

## 3. What the best open-source setups and research say (and what was copied)

Frameworks (stars from GitHub page copies, 28 Oct-30 Nov 2026): agency-agents 171k (role files with deliverables and success
metrics), MetaGPT 71k (SOPs in prompts), AutoGen 62k (archived), CrewAI 61k (guardrails, structured output, human in the loop),
LangGraph 44k (interrupts), Agno 43k, ChatDev 35k, OpenAI Agents SDK 30k (guardrails), smolagents 30k, CAMEL 18k. None checks facts
out of the box.

| Change | Evidence |
|---|---|
| Claim check in code before the judge (`facts_check.py`) | FActScore (Min et al. 2023, arXiv 2305.14251): only 58% of a chat model's atomic facts supported; CRITIC (2305.11738): critique needs an outside tool; Huang et al. 2023 (2310.01798): self-correction without outside feedback made results worse (75.8% to 38.1% on one test) |
| Judge from another model family | Zheng et al. 2023 (2306.05685): self-preference bias; Panickssery et al. 2024 (2404.13076); PoLL juries (2404.18796): mixed-family panel beat one big judge at 7x lower cost |
| Rubric scores 1-5 instead of PASS/FIX | G-Eval (2303.16634): rubric + reasoning best match to human ratings (Spearman 0.514) |
| Stop when the same fix comes back | MAST (Cemri et al. 2025, 2503.13657): 14 failure modes, about a quarter are verification and stopping problems |
| Role SOPs (`00-hq/agents/sops/`) | MetaGPT (2308.00352); agency-agents deliverable + success-metric pattern |
| Fixed eval set re-run on every model change (`eval_quality.py`) | EvalGen (2404.12272): judges must be checked against graded samples |

## 4. Best free model per task

See `model-map-2026-12-11.md`. Short version: OpenRouter first for code, reasoning and reviews (Nemotron 3 Ultra 550B, the
strongest free open model there); Qwen 3.8 27B (Chinese, open) on Groq for Telugu/Hindi; Gemini 3.8 Flash (best free model on
LMArena text) for customer copy until its ~20/day runs out; Flash-Lite for extraction and long files. OpenRouter free gives only 50
calls a day for all its free models, so bulk jobs stop using it at a soft cap and leave the rest for code and reasoning.

## 5. Before vs after (eval, 12 fixed past tasks, 2 per job type)

Run 2 (Actions run 48652831506, 11 Dec 03:04-04:19 IST). Same 12 tasks, same new checks for both fresh arms, so the only
difference between "old models" and "new routes" is the model choice. Jury: Groq gpt-oss-120b, Groq Qwen 3.8 27B, Gemini 3.5
Flash-Lite, skipping the writer's own family; scores 1-5.

| | Saved drafts (survivors) | Old model list, fresh | New per-task routes, fresh |
|---|---|---|---|
| Mean score | 4.30 | 3.69 | **4.12** |
| Accuracy (facts backed by repo files) | 4.17 | 3.29 | **4.17** |
| Usefulness | 4.08 | 3.33 | 3.72 |
| Complete | 4.25 | 3.50 | 3.67 |
| Rules | 4.71 | 4.62 | 4.94 |
| Judges saying "needs rework" | 29% | 58% | 50% |
| Passed the checks (of 12) | - | 8 | 8 |
| Passed on the first try | - | 3 | 4 |
| Model calls used | - | 47 | 43 |

Head to head on the 9 tasks where both fresh drafts got scores: new routes better on 6, same on 2, worse on 1 (K242, Telugu font
licence check: 3.0 vs 3.12). Writers used by the new routes: Nemotron 3 Ultra (OpenRouter) for code, reasoning and reviews, Qwen
3.8 (Groq) for Telugu, Gemini 3.8 Flash for copy, Flash-Lite for extraction.

Read with care: 12 tasks is a small sample; Groq answered 429 (busy) 84 times in the run, so the old arm mostly ran on gpt-oss-20b
(which is also what happens to live jobs when Groq is busy) and 3 new-route drafts got no jury score. Saved drafts score highest
because they are the ones that already passed up to 3 tries and a human look. Run 1 (48649687223) compared saved drafts with
first tries during a live agents run and was unfair (3.52 vs 4.25); it led to the fairer design above.

Why OpenRouter sat idle before this change: `ordered()` (A229, 26 Nov) put Groq first for every job, so OpenRouter only got a job
when Groq failed. On 10 Dec the agents made about 270 model calls and 6 went to OpenRouter; Akhil's OpenRouter activity page
showed 112 requests in the month to 11 Dec, all Nemotron.

## 6. Still weak
- One-off tasks get their job type guessed from owner and title words; Claude sessions should set `"kind"` when they queue a task.
- Gemini's free limits are not published by Google (20/day for 3.8 Flash is a developer report).
- The review pile still needs Akhil's eyes; the editor only orders it.
- The autoresearch "improve" step is described as ON in `agents/README.md` but no workflow runs it now.
