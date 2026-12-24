# Ledger Peaks rebuild research (23 Dec 2026)

Why: Akhil, 23 Dec 2026, said the Ledger Peaks page was a basic page with no real-time integration and no UI detailing. This
file is the research step before the rebuild. Every row names its source and the day it was read. Preprints and news are
marked. Firecrawl credits ran out today, so web reads used WebSearch/WebFetch; the GitHub API is blocked in this session, so
repo stars come from `research/deep-scan-v2.md` (read Oct 2026, ±10%) and are not re-checked today.

## 1. Competitors worldwide (prices read 23 Dec 2026 unless noted)

| Product | What a buyer gets | Price | Evidence of users | Gap we can fill |
|---|---|---|---|---|
| Helicone | Proxy logging, cost per request, caching | Hobby free (10k requests, 7-day retention); Pro $79/mo; Team $799/mo; Enterprise custom ([helicone.ai/pricing](https://helicone.ai/pricing)) | not found today | Needs the buyer to route traffic through a proxy before any number appears |
| Langfuse (ClickHouse) | Tracing, evals, cost per trace | Hobby free (50k units, 30 days); Core $29/mo; Pro $199/mo; Enterprise $2,499/mo ([langfuse.com/pricing](https://langfuse.com/pricing.md)) | Acquired by ClickHouse 16 Jan 2026; 63 Fortune 500 and 19 Fortune 50 users, 23.1M SDK installs a month ([ClickHouse blog](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability), company's own claim) | Needs SDK instrumentation first; no cross-provider "what would this cost on model X" from past exports |
| Vantage | Cloud + AI cost reports incl. OpenAI and Anthropic | Starter free (≤$2,500 tracked spend); Pro $30/mo; Business $200/mo ([vantage.sh/pricing](https://vantage.sh/pricing), stored copy 17 Nov 2026) | not found today | Needs read keys to the buyer's provider accounts; per-customer split only if tags exist |
| OpenAI / Anthropic usage dashboards | Spend per day, project, key, workspace | Free | Every API customer | Per key/project/workspace at most, no business context ([FinOps Foundation, Oct 2026](https://www.finops.org/wg/token-economics/)) |
| LiteLLM (OSS, MIT outside `enterprise/`) | Gateway with spend logs and a 7,700-entry model price map | Free self-host | 58-61k stars (deep-scan-v2) | A gateway, not a report; its price file is our live price source |
| CloudZero, OpenMeter | Cloud unit cost / usage metering | not re-checked today | not re-checked | n/a |

Top complaints (added 24 Dec 2026, read through Firecrawl's Reddit provider; forum posts, not surveys):
- "Why the heck is LLM observation and management tools so expensive?" (r/LLMDevs, 14 Mar 2025, 727 upvotes, 89 comments,
  [link](https://www.reddit.com/r/LLMDevs/comments/1jb1knr/)): the poster only wants to "monitor my token usage" and lists
  Langfuse ($100/mo for experiments), PromptLayer ($50/mo for 100k requests), HoneyHive (sales call past 10k events). Replies
  point to self-hosted Langfuse, Phoenix and Opik; one notes observability bills are often an engineering team's #2-#3 cost.
- "Why is calculating LLM cost not solved yet?" (r/LLMDevs, 16 Feb 2026, [link](https://www.reddit.com/r/LLMDevs/comments/1r6dw99/)):
  Logfire, Phoenix and Langfuse totals "don't end up matching" the provider dashboard; prices must be kept up to date by hand;
  replies name cache-write vs cache-read asymmetry, reasoning tokens and long-context price tiers as the causes, and say
  LiteLLM's price data "isn't perfect, but is directionally consistent". One reply says Portkey open-sourced an MIT price
  database (github.com/portkey-ai/models; a vendor's own claim, not checked here).

## 2. Willingness to pay

- Evidence that companies pay for LLM cost tooling: Langfuse's acquisition and enterprise list (company's own numbers, above);
  FinOps Foundation: 98% of State of FinOps 2026 respondents manage AI spend, up from 31% two years before
  ([finops.org token economics, updated 28 Oct 2026](https://www.finops.org/wg/token-economics/)).
- Evidence for a **one-off $299 / ₹4,999 audit pack** from an unknown seller: **no evidence found**. Comparable tools sell
  monthly subscriptions at $29-$199. Demand for our exact offer is unproven; the free in-browser X-ray is the way to measure it.

## 3. Open-source bases

| Repo | Stars (deep-scan-v2) | Licence | Use |
|---|---|---|---|
| BerriAI/litellm `model_prices_and_context_window.json` | 58-61k | MIT (outside `enterprise/`), LICENSE read today | Live price source (fetched by our Action, read today: 7,723 entries) |
| OpenRouter `GET /api/v1/models` | n/a (public API) | API terms; we store only prices + ids | Second live price source; blocked from this session, fetched by the Action |
| pydantic/genai-prices | 337-390 | MIT | Already the Python engine's source (cross-check) |
| langfuse/langfuse | 20k+ (ClickHouse blog) | MIT core | Import format only; the monitoring guide points buyers to self-host it free |

## 4. Papers and standards (abstracts opened)

| Source | Type | Finding | Date |
|---|---|---|---|
| Chen, Zaharia, Zou, *FrugalGPT* ([arXiv 2305.05176](https://arxiv.org/abs/2305.05176)) | **preprint** | LLM cascades can match GPT-4 with up to 98% lower cost on their benchmarks | May 2023 |
| Ong et al., *RouteLLM* ([arXiv 2406.18665](https://arxiv.org/html/2406.18665v4)) | **preprint** | Learned routers cut cost over 2x without losing quality on public benchmarks | v4 Feb 2025 |
| Lumer et al. (PwC), *Don't Break the Cache* ([arXiv 2601.06007](https://arxiv.org/html/2601.06007v2)) | **preprint** | Prompt caching cut API cost 41-80%; prompts under the minimum prefix (1,024 tokens OpenAI/Anthropic, 4,096 Google) get nothing; timestamps or user data early in the prompt break the cache | Jan 2026 |
| FinOps Foundation, *Managing AI Token Costs from Direct Model Provider APIs* ([link](https://www.finops.org/wg/token-economics/)) | white paper | Invoices stop at key/project; spend spikes within hours; harness costs (vector DB, embeddings, observability) are 40-60% of feature spend; measure a 30-60 day baseline before budgets; right-size models first, then caching and batching; track cost per query, per active user | 28 Oct 2026 |
| FOCUS 1.2 / 1.3 ([Linux Foundation, 11 Dec 2025](https://www.linuxfoundation.org/press/finops-foundation-launches-focus-1.3-to-deepen-cloud-and-saas-billing-transparency-announces-expanded-vendor-support-for-focus-1.2)) | spec | 1.2 extends to SaaS/PaaS; 1.3 adds split shared cost, contract commitments, recency flags; AI is named as a future scope, so a token-level FOCUS does not exist yet | Dec 2025 |
| NIST AI RMF 1.0 ([nist.gov](https://www.nist.gov/itl/ai-risk-management-framework)) and AI 600-1 GenAI Profile ([PDF](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)) | framework | Functions Govern, Map, Measure, Manage | Jan 2023 / Jul 2024 |
| EU AI Act after the AI Omnibus ([FPF](https://fpf.org/blog/the-ai-act-implementation-timeline-what-changes-under-the-ai-omnibus)) | legal analysis (secondary) | General application and Art. 50 transparency from 2 Aug 2026; Art. 50(2) for existing systems 2 Dec 2026; Annex III high-risk moved to 2 Dec 2027; Annex I to 2 Aug 2028 | read 23 Dec 2026 |

## 5. What we change (each finding becomes a build decision or a test)

1. **No proxy, no keys, no upload.** Every competitor needs a proxy, an SDK or account keys first. Ledger Peaks reads the
   exports the buyer already has, in a Web Worker in their browser. Test: the UI flow test fails if any request carries file bytes.
2. **Nine export formats** (OpenAI, Anthropic, Azure OpenAI, AWS Bedrock, Google Vertex/Gemini, OpenRouter, LiteLLM, Langfuse,
   generic): one parser each, auto-detected, each with a realistic fixture and a test.
3. **Attribution first** (FinOps: invoices stop at key/project): cost per customer and per feature, plus an "unattributed"
   share shown in red when over 20%, with the tag to add. Test: unattributed maths.
4. **Live prices, dated.** A scheduled GitHub Action writes `prices.json` from LiteLLM's MIT price file and OpenRouter's public
   models API; the app shows "Prices as of <date>" and the source of every model's price. Unknown models stay "unpriced", never ₹0.
5. **Baseline honesty:** forecast and anomaly flags say "low confidence" when the data covers under 30 days (FinOps 30-60 day
   baseline). Test.
6. **Harness costs field:** the buyer can add monthly non-token costs; unit costs include them when set (FinOps 40-60%).
7. **Cache what-if only where it can work:** only models with a published cache-read price, only for rows whose average
   input per request is at or above the provider's minimum prefix (1,024 / 4,096). The hit rate is a slider the buyer sets,
   shown in the sentence. Test.
8. **Model-switch what-if from real prices only,** with the routing papers' caveat that quality must be checked on their own
   evals (FrugalGPT, RouteLLM are preprints on public benchmarks). No savings % is shown that is not computed from their rows.
9. **Batch what-if** uses the published batch prices from the price file, only for providers that have them.
10. **Anomalies:** robust z-score on daily cost (median and MAD, flag at 3.5; Iglewicz and Hoaglin 1993), so one spike does
    not hide another. Test with a planted spike.
11. **FOCUS-like export:** CSV columns follow FOCUS names (ChargePeriodStart, BilledCost, BillingCurrency, ConsumedQuantity,
    ConsumedUnit, ServiceName, ResourceName, Tags) with token columns added, since FOCUS has no AI scope yet.
12. **Evidence pack wording:** mapped to NIST AI RMF functions and ISO/IEC 42001 clauses with "this is evidence for your own
    review, not a certification or a statement of compliance" on every page; EU AI Act dates from the post-Omnibus timeline.
14. **Bill vs list reconciliation** (Reddit, Feb 2026: tools never match the bill): when an export carries the charged
    amount, the bill is the cost and the data-quality card shows billed vs list on the same rows with the usual causes
    (credits, long-prompt tiers, reasoning tokens, price changes). Test: dom_smoke.mjs.
15. **No subscription, no sign-up** (Reddit, Mar 2025: subscription fatigue for "just token usage"): the X-ray is free with
    no account; the paid part is one payment; the monitoring guide uses free self-hosted LiteLLM or Langfuse.
13. **Price:** keep ₹4,999 (Akhil, 23 Dec). USD: the README records $299 (Akhil, 22 Dec), kept in the catalog. Proposal for
    Akhil, from the table above: $149, because a one-off pack from a new seller has no sales evidence and $149 sits under two
    months of Helicone Pro ($158) and one month of Langfuse Pro ($199). His decision.
