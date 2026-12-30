# OW-first-product-pm-api · Product manager, APIs (Product): Would anyone pay for charts as an API?

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-30T14:23:12Z · status: waits for the free editor (closer.py)_

Target: Small newsrooms and automated content sites—users needing visual data stories without the dev overhead.
Endpoint: `POST /v1/chart-story`—payload: JSON data and theme; response: SVG or interactive HTML.
Limits: 5 requests per minute—throttled to protect the LLM budget.
Costs: Claude 3.5 Sonnet API—the heavy lifter. Cloudflare Workers—negligible on the free tier (00-hq/CLOUDFLARE.md).
Build. High-margin B2B potential. Current Chart Story (08-microapps/chart-story/README.md) requires a user's paid Claude plan; an API shifts that cost to us. We charge a premium for the convenience.

Lawyer read: none needed for these findings.
