# Agent Team Template v1: research before the rebuild (23 Dec 2026)

Internal note. Nothing here is listed, priced or public. Labels: [own] the maker's own page; [paper] arXiv preprint (not peer reviewed unless said); [news/blog] secondary; [stored] the fetch tool served a stored copy, date given. Firecrawl credits ran out today and this session cannot reach github.com's API or openrouter.ai, so live star counts and one CORS check could not be made; the figures below give their date.

## 1. Competitors and free substitutes

| Product | Kind | Price | Signal of demand | Top complaint / gap |
|---|---|---|---|---|
| crewAI (crewAIInc/crewAI) | Python framework | free, MIT | 41,871 stars, Jan 2026 [blog: dev.to/ialijr, stored 20 Dec] | a library, not a running team: you write the code, host it, pay the model bill |
| AutoGen (microsoft/autogen) | framework | free (CC-BY-4.0 docs / MIT code) | 52,927 stars, Jan 2026 [same] | same; Microsoft now points new work to its Agent Framework |
| Agno | framework + runtime | free, Apache-2.0 | 36,414 stars, Jan 2026 [same] | needs a server you run |
| LangGraph / LangChain | framework | free, MIT | LangChain 122,850 stars [same] | graph code, not a product |
| OpenAI Agents SDK | framework | free, MIT | not re-counted today | built around paid OpenAI models |
| GitHub Agentic Workflows (github/gh-aw) | Actions + Markdown agents | free, MIT | ~5.5k stars [own, stored 27 Oct] | needs Copilot/Claude/Codex engines (paid seats or keys); no team, task board or approval queue; its "safe outputs" (writes held and checked in a separate job) is the idea we copy |
| run-gemini-cli (google-github-actions) | one scheduled agent | free, Apache-2.0 | ~2.1k stars (12 Dec note) | one agent, no queue, no checker, no board |
| n8n templates (Creator Hub, Gumroad) | workflow JSON | free to ~$197 | "Zero sales on the paid one so far" (n8n forum, 6 Nov 2026); "My EUR 9 kit sold 0 in 7 weeks" (forum title, 9 Dec 2026) | buyers "get stuck on credentials, OAuth apps, webhooks"; "most business owners don't buy the template, they buy the outcome" (same thread) |
| 32 paid packs checked 12 Dec (COMPARISON-AND-PRICE.md) | skill packs, agent kits | $17-$297 | only public revenue found: ClaudeKit $84,727 all time, $1,446 last 30 days (TrustMRR, 12 Dec) | "paid for a template and got nothing after payment"; "doesn't work as stated" |

Willingness to pay: **weak evidence.** Apart from ClaudeKit (a Claude Code kit, not a scheduled team), no seller shows sales counts, and two n8n template sellers report zero sales. The forum thread says setup help sells better than files. That supports keeping the low price and the setup-call tier, and making setup itself the product's strongest part.

## 2. Free-tier facts the template depends on (re-checked today)

- **Groq free plan:** openai/gpt-oss-120b, gpt-oss-20b and qwen/qwen3.8-27b each **10 requests/min, 100 requests/day**, 8K tokens/min, 200K tokens/day [own: console.groq.com/docs/rate-limits, stored 23 Dec 2026 13:26 UTC]. The v0.4 config assumed 1,000/day. Groq sends `retry-after` on 429 and `x-ratelimit-remaining-requests`.
- **OpenRouter free models:** the daily ceiling depends on credits ever bought; `GET /api/v1/key` reports `free_model_daily_requests` [own: openrouter.ai/docs/api/reference/limits, stored, table missing]. The v0.4 cap of 50/day stays as the safe default.
- **GitHub Pages:** on GitHub Free, Pages works only in **public** repositories [own: docs.github.com githubs-plans, stored 27 Oct]. GitHub Free gives 2,000 Actions minutes a month [same].
- **GitHub REST API** allows cross-origin calls from browsers (GitHub docs, CORS section; not re-fetched today), so a static page can read runs and files with the buyer's own token.

## 3. Papers

| Paper | Status | What it says | What we build from it |
|---|---|---|---|
| Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* arXiv 2503.13657 | preprint v3, 26 Oct 2025 | 14 failure modes in 3 groups from 1,642 traces of 7 frameworks (kappa 0.88). Biggest: step repetition 15.7%, reasoning-action mismatch 13.2%, unaware of termination 12.4%, disobey task spec 11.8%, incorrect verification 9.1%, no/incomplete verification 8.2%. Clear roles and a final authority gave +9.4%; a high-level verification step +15.6% (ChatDev) | each task has one owner and a written deliverable; hard stop rules (max tries, budget); a checker on a different provider; mechanical checks before the model checker; a repeat detector (same draft twice = sent back) |
| Debenedetti et al., *Defeating Prompt Injections by Design* (CaMeL), arXiv 2503.18813 | preprint v2, 24 Jun 2025 | untrusted data "can never impact the program flow"; 77% of AgentDojo tasks with provable security vs 84% undefended | the runner's control flow comes only from trusted files (config, owner-approved tasks); text from issues, files and drafts is data; any action an agent proposes is held for a human |
| Beurer-Kellner et al., *Design Patterns for Securing LLM Agents against Prompt Injections*, arXiv 2506.08837 | preprint v3, 27 Jun 2025 | six patterns: Action-Selector, Plan-Then-Execute, LLM Map-Reduce, Dual LLM, Code-Then-Execute, Context-Minimization | Plan-Then-Execute: the only actions are a fixed list the code knows (save draft, notify, send back); Dual LLM in spirit: the model that drafts has no tools; Context-Minimization: an issue from a stranger never reaches a model until an owner labels it |

## 4. What we change (each line is a build decision or a test)

1. **Setup is the product** (forum complaints): `python3 agents/setup.py` one-command doctor (files, keys, models, GitHub settings when a token is given) + a guided setup page in the buyer's repo that checks secrets by name (never values), Actions write permission, Pages, labels, and runs a live model check through a workflow, so keys stay in GitHub. Test: doctor finds each seeded mistake.
2. **Live dashboard** reading the GitHub API with the buyer's token in their browser only (memory by default, session storage on request, never sent anywhere but api.github.com; CSP enforces it). Conditional requests (ETag) so polling every 20 s costs no rate limit when nothing changed. Works from GitHub Pages (public repos) or as a file opened on the computer (private repos on Free, since Pages needs a public repo). Tests: API client, ETag, backoff, rendering with hostile text.
3. **Groq cap fixed to 100/day per model** and the per-minute limit respected (`retry-after` honoured, exponential backoff with jitter). Test: 429 with retry-after waits that long; daily-cap 429 moves to the next provider.
4. **Real-time integrations, each off until its secret exists:** Telegram (send + approve/reject replies from the one allowed chat), Slack and Discord webhooks, email digest by the buyer's SMTP or Resend free tier, GitHub Issues as the task inbox with `/approve` and `/redo` comments from people with write access. Tests: each sender's request shape, allow-listing, and that nothing is sent without a secret.
5. **Prompt-injection safety (CaMeL, patterns paper):** issues from people without write access become tasks only after an owner adds the label; agents cannot call tools; any "send/publish/pay/delete" request in a draft is flagged and never acted on; untrusted text is fenced as data in prompts. Tests: injected text in an issue and in a file changes nothing.
6. **Failure modes (MAST):** budget cap per day and per run, max tries, repeat-draft detector, termination rules, audit log (hash-chained JSON lines) of every model call, verdict, approval and notification. Tests: budget stops the run; a tampered audit line is detected.
7. **Honest costs:** the dashboard shows $0.00 for free models and says why; it counts calls against each provider's free daily limit.
8. **Price:** keep ₹299 / $9 and the ₹499 / $15 setup-call tier (Sir's approval, 12 Dec). Proposal only: v1 is a bigger product, and the comparable band is $27-$79 with no sales data, so a later test at $19 for the template is reasonable once the first 10 buyers' refund rate is known.

## Sources (opened today or stored copies as dated)
- arxiv.org/abs/2503.13657 and arxiv.org/html/2503.13657v3; arxiv.org/abs/2503.18813; arxiv.org/abs/2506.08837 and arxiv.org/html/2506.08837v3
- github.com/github/gh-aw; dev.to/ialijr/top-10-most-starred-ai-agent-frameworks-on-github-2026-3d4o
- console.groq.com/docs/rate-limits; openrouter.ai/docs/api/reference/limits; docs.github.com/en/get-started/learning-about-github/githubs-plans
- community.n8n.io/t/do-people-actually-pay-for-n8n-templates-or-only-for-someone-to-set-them-up/326627
- earlier notes: RESEARCH-AND-PRICE.md (10 Dec), COMPARISON-AND-PRICE.md (12 Dec), LEGAL-READ-2026-12-13.md
