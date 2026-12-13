# Legal + Advisory agent teams: patterns to borrow (research, 13 Dec 2026)

Method: GitHub API and openrouter.ai were blocked from the shell, so data comes from fetched pages, mostly cached copies dated Sep-Dec 2026 (date in brackets); stars are approximate. UNVERIFIED = one place only or third-party only.

## 1. Legal AI repos

| Repo | Stars [copy date] | Licence | Idea worth copying |
|---|---|---|---|
| [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) (legal plugin) | 36.7k [23 Nov] | Apache-2.0 | Playbook review: each clause checked against *standard position / acceptable range / escalation trigger*; a 5x5 severity x likelihood risk matrix; every skill says "assists, not legal advice". |
| [matematicsolutions/awesome-matematic-skills-en](https://github.com/matematicsolutions/awesome-matematic-skills-en) (verification-foundation, installed locally) | n/a | Apache-2.0 | Syllogism scaffold that names weak links; CUAD 41-clause checklist (present/absent/risky, quote not paraphrase; CC BY 4.0); builder-attacker-synthesizer-verifier red team, high-stakes only; "deliverable fidelity" (final text kept every finding). |
| [PKU-YuanGroup/ChatLaw](https://github.com/PKU-YuanGroup/ChatLaw) | 7.6k [4 Nov] | **AGPL-3.0, do not copy code** | Multi-agent SOP copied from law-firm workflow: info gathering, legal research, advice, final report. Idea only. |
| [Open-Source-Legal/OpenContracts](https://github.com/Open-Source-Legal/OpenContracts) | ~1.5k [27 Oct] | MIT | Every answer must cite the document and span it came from; extraction as a grid of NL queries with human approve/reject per cell. |
| [AndrewZhe/lawyer-llama](https://github.com/AndrewZhe/lawyer-llama) | ~1.0k [21 Oct] | Apache-2.0 | Put the relevant statute articles in the input before generating; quality rises. |
| [FudanDISC/DISC-LawLLM](https://github.com/FudanDISC/DISC-LawLLM) | 954 [7 Oct] | Apache-2.0 | Syllogism-shaped instructions + retrieval over 800+ statutes; judge rubric = accuracy/completeness/clarity 1-5. |
| [HazyResearch/legalbench](https://github.com/HazyResearch/legalbench) | 664 [10 Dec] | per-task licences | Use a few task types as a regression test set for our legal agent. Check each task's licence. |
| [lawglance/lawglance](https://github.com/lawglance/lawglance) (India) | 322 [19 Sep] | Apache-2.0 | Agent loops a `retrieve_docs` tool (ChromaDB) until it has enough, then gives a cited answer; corpus: Constitution, BNS/BNSS/BSA 2023, Consumer Protection Act 2019, IT Act 2000. Best Indian fit. |
| [ShubhamKumarNigam/NyayaRAG](https://arxiv.org/html/2508.00709v3) (India) | not checked | **none stated, do not copy code** | 56k SC judgments; adding statutes raised accuracy 62.3% to 67.1%, precedents alone hurt explanations. |


## 2. Multi-agent advisory / debate repos

| Repo | Stars [copy date] | Licence | Idea worth copying |
|---|---|---|---|
| [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) | ~122k [10 Nov] | Apache-2.0 | 4 analysts, then bull vs bear debate (`max_debate_rounds`), risk team, final approver who can reject. |
| [FoundationAgents/MetaGPT](https://github.com/FoundationAgents/MetaGPT) | 71.3k [16 Nov] | MIT | "Code = SOP(Team)": roles follow written SOPs, as we already do. |
| [virattt/ai-hedge-fund](https://github.com/virattt/ai-hedge-fund) | 64.1k [21 Oct] | MIT | Persona "investor agents"; strong disclaimer (education only, not advice, no trades). |
| [microsoft/autogen](https://github.com/microsoft/autogen) | 61.8k [10 Nov] | MIT | **Archived**; don't build on it. |
| [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | 60.6k [7 Nov] | MIT | Agent = role/goal/backstory; task = `expected_output`; hierarchical manager checks results. |
| [karpathy/llm-council](https://github.com/karpathy/llm-council) | 26.3k [8 Nov] | **none shown**, idea only | Answer alone, then *anonymised* peer ranking, then a chairman synthesises. |

Also checked: ChatDev 34.7k Apache-2.0, CAMEL 18.1k Apache-2.0, llm_multiagent_debate 563 (no licence shown).

## 3. Papers: finding, then rule for our agents

- **Dahl et al. 2024, Large Legal Fictions** [arXiv 2401.01301](https://arxiv.org/abs/2401.01301), DOI 10.1093/jla/laae003. Hallucination 58% (GPT-4) to 88% (Llama 2) on case questions (v1 abstract); models accept false premises and can't tell when wrong. *Rule: cite only retrieved text; challenge the request's premise.*
- **Magesh et al. 2024/25, Hallucination-Free?** [arXiv 2405.20362](https://arxiv.org/abs/2405.20362). Lexis+ AI / Westlaw tools still hallucinate 17-33% despite RAG. *Rule: a separate checker verifies each citation exists and supports the claim.*
- **Guha et al. 2023, LegalBench** [arXiv 2308.11462](https://arxiv.org/abs/2308.11462) (NeurIPS 2023). 162 tasks, 6 reasoning types, 20 LLMs. *Rule: keep a labelled test set; re-run on model change.*
- **Jiang & Yang 2023, Legal Syllogism Prompting** [arXiv 2307.08321](https://arxiv.org/abs/2307.08321). Law / facts / conclusion; zero-shot beat CoT on CAIL2018. *Rule: legal output in IRAC form.*
- **Du et al. 2023, Multiagent Debate** [arXiv 2305.14325](https://arxiv.org/abs/2305.14325) (ICML 2024). Agents answer, read each other, revise over rounds; fewer hallucinations. *Rule: high-stakes items get 2-3 drafters from different families + 1-2 rounds.*
- **Zheng et al. 2023, LLM-as-a-Judge** [arXiv 2306.05685](https://arxiv.org/abs/2306.05685). Position, verbosity, self-enhancement bias; >80% human agreement. **Panickssery et al. 2024** [arXiv 2404.13076](https://arxiv.org/abs/2404.13076): models favour their own text. *Rule: different-family judge, anonymised drafts, swapped order, checklist not length.*
- **Pre-mortem.** Klein 2007, "Performing a Project Premortem", HBR 85(9):18-19; builds on "prospective hindsight" (Mitchell, Russo & Pennington 1989); the popular "+30%" figure is UNVERIFIED. *Rule: advisor writes "12 months on this failed; top 5 reasons" before recommending.*
- **Islam et al. 2023, FinanceBench** [arXiv 2311.11944](https://arxiv.org/abs/2311.11944). GPT-4-Turbo + retrieval wrong or refused on 81% of questions (10,231-question set). *Rule: numbers come from cited sources; maths runs in code.*
- **Chen et al. 2025, Standard Benchmarks Fail: auditing LLM agents in finance must prioritise risk** [arXiv 2502.15865](https://arxiv.org/abs/2502.15865). Hallucinated facts and stale data are the hidden failures. *Rule: every data point has URL + "as of" date; stale data rejected.*
- **Torres et al. 2026, FinAbstain** [arXiv 2607.24875](https://www.alphaxiv.org/abs/2607.24875) (simulated results only). Abstaining on high disagreement/missing evidence: 0.688 accuracy at 72% coverage vs 0.606 always answering. *Rule: "INSUFFICIENT DATA" is a valid PASS.*

## 4. Free models (checked 12-13 Dec 2026)

**OpenRouter `:free`** ([models?max_price=0](https://openrouter.ai/models?max_price=0), [free collection](https://openrouter.ai/collections/free-models)). Chat: `nvidia/nemotron-3-ultra-550b-a55b:free` (1M ctx, 550B MoE, GPQA 86.7, IFBench 81.4; NVIDIA logs prompts, not for confidential data), `nvidia/nemotron-3.5-super-vl:free` (1M), `nvidia/nemotron-3.5-lightning:free` (1M), `meta/muse-ember-1.1:free` (1M, "lightweight execution" model, no benchmarks), `google/gemma-4-31b-it:free` (262K, GPQA 85.7 reasoning), `google/gemma-4-26b-a4b-it:free`, `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`. Embed/rerank: `nvidia/nemotron-3.5-embed-8b:free`, `nvidia/nemotron-3.5-rerank-8b:free`.
**No Chinese model (DeepSeek, Qwen, GLM, Kimi, MiniMax) is on the OpenRouter free list today** (both pages agree). Limit: 50 free requests/day, 1,000/day once 10 credits have ever been bought ([FAQ](https://openrouter.ai/docs/faq.md)). The raw `/api/v1/models` JSON was only partly readable (5 free ids seen), so not checked end to end.

**Groq** ([models](https://console.groq.com/docs/models), [rate limits](https://console.groq.com/docs/rate-limits)). Production: `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `llama-3.3-70b-versatile`, `llama-3.1-8b-instant` (131K). Preview: `qwen/qwen3.8-27b`, `minimaxai/minimax-m2.7` (196K). Table: gpt-oss-120b / gpt-oss-20b / qwen3.8-27b = 30 RPM, 1K RPD, 8K TPM, 200K TPD. Page mixes Free and Developer labels, so free limits are not cleanly stated. Llama-3.3-70b and MiniMax limits not in the table (UNVERIFIED).

**Google Gemini API** ([pricing](https://aistudio.google.com/docs/pricing), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)). Free of charge: `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-2.5-flash-lite`, Gemma 4, `gemini-embedding-2`. Not free: `gemini-4-carbon`, `gemini-4-neon`, `gemini-3.1-pro-preview`. Free-tier prompts are used to improve Google products. Per-model limits are shown only inside AI Studio; one forum post (3 Sep 2026) reports 20 RPD for 3.8 Flash and 500 RPD for Flash-Lite (UNVERIFIED).

**Cloudflare Workers AI** ([pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [28 Jul 2026 change](https://developers.cloudflare.com/changelog/post/2026-07-28-models-require-workers-paid/)). 10,000 neurons/day free, resets 00:00 UTC. Free plan LLMs include `@cf/openai/gpt-oss-120b`, `@cf/qwen/qwen3.8-27b`, `@cf/zai-org/glm-4.7-flash` (cheap: 36,400 neurons/M output, roughly 250K output tokens/day), `@cf/moonshotai/kimi-k2.5` (272,727/M output, roughly 30K output tokens/day), `@cf/nvidia/nemotron-3-120b-a12b`. Paid-only now: DeepSeek V4 variants, GLM 5.2/5.3, Kimi K2.6/K2.7.

**Recommendation**
- *Legal review:* draft with `nvidia/nemotron-3-ultra-550b-a55b:free` (1M ctx, best IFBench of the free set) for public pages/offers/listings only (NVIDIA logs prompts). Judge: `openai/gpt-oss-120b` on Groq. Fallback: `gemini-3.8-flash`.
- *Business reasoning with numbers:* `openai/gpt-oss-120b` on Groq (1K RPD; Cloudflare backup), arithmetic in Python. Judge: `google/gemma-4-31b-it:free` or Nemotron Ultra.
- *Chinese model free today:* `qwen/qwen3.8-27b` (Groq preview) or `@cf/zai-org/glm-4.7-flash`; use as a debate voice, not main drafter.
- Confirmed: Nemotron Ultra (3 OpenRouter pages); gpt-oss-120b (Groq x2 + Cloudflare); qwen3.8-27b (Groq + Cloudflare); Gemini 3.8 Flash free (Google pricing only); its 20 RPD UNVERIFIED.

## What to build in (12 rules)

1. **No source, no claim.** Legal points cite URL + section + quote; numbers cite URL + "as of" date. Judge FAILs uncited claims.
2. **Citation checker step** in code: each cited URL/section exists and contains the quote.
3. **Legal output in IRAC/syllogism form**: Rule (quoted) / Facts / Application / Conclusion / Weak links.
4. **Statute corpus first, cases second** (NyayaRAG); start from lawglance's act list, confirm text on India Code.
5. **Playbook file** (`legal_playbook.md`): decided prices, refunds, allowed claims as standard/acceptable/escalate; pages diffed against it each run.
6. **Severity x likelihood score + mandatory `NEEDS_LAWYER` flag** for severity 4+, contracts, tax, data-protection, IP. Never "this is legal"; say "no issue found against playbook; not legal advice".
7. **Challenge the premise**: restate the request's assumption and say if it is wrong.
8. **Advisory = data or abstain.** Verdicts: RECOMMEND / DON'T / INSUFFICIENT DATA (list what's missing).
9. **Numbers in code, not in the model**: break-even, margins, CAC computed in Python from cited inputs.
10. **Bull vs bear + pre-mortem** for every decision; a different-family judge decides.
11. **Judge hygiene**: other family, anonymised, order swapped, fixed rubric, length cap.
12. **Cost gate + data gate**: debate/red-team only for high stakes; logging free endpoints (NVIDIA, Gemini free) never get customer data, contracts or secrets.

Licences: copy code only from MIT/Apache repos above, keeping their notices; ChatLaw (AGPL), llm-council and NyayaRAG (no licence shown) are idea-only.
