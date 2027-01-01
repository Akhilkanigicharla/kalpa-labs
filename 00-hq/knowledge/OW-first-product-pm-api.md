# OW-first-product-pm-api · Product manager, APIs (Product): Would anyone pay for charts as an API?

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T23:26:22Z · status: waits for the free editor (closer.py)_

Target: B2B SaaS developers and report automation tools. These users need to turn raw data into visual stories without building custom charting logic for every report.

Endpoint: `POST /v1/chart-story`
Input: JSON containing the dataset and a narrative goal.
Output: A hosted image URL of the generated chart.

Limits and Costs (Free Tier):
- Requests: 100,000 requests per day via Cloudflare Workers (`00-hq/CLOUDFLARE.md`).
- CPU Time: 10ms per request on the free tier (`00-hq/CLOUDFLARE.md`).
- LLM Cost: UNVERIFIED. The current Chart Story skill relies on a paid Claude plan for code execution (`COMPANY FACTS`). An API would require a separate API key and payment per token.

DROP. The current value of Chart Story is its integration as a Claude skill. Moving it to an API requires building a full backend to handle code execution and LLM orchestration, which increases costs and removes the seamless user experience of the skill.
