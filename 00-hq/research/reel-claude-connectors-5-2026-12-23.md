# Reel check: "5 Claude connectors worth installing" (23 Dec 2026)

Akhil sent a Facebook reel at 11:24 IST (creator: Felix H Mohr, animated explainer). Read signed out in the cloud browser:
caption, on-screen text and Facebook's own video summary. Comments (10) need a Facebook sign-in, so they were not read;
the caption asks viewers to comment "CONNECT" for a setup prompt, so the comments are almost certainly that word.
No checklist, so this is a tools check, not a new standard.

**Answer first:** Kalpa already has 3 of the 5 working (Firecrawl, PostHog, Playwright). Perplexity stays out (paid API,
no standing free tier). Composio is a SKIP (it holds the sign-in tokens for every connected app, and it was breached in
May 2026; n8n on our own Oracle server does the same job for free). The one real gap the reel points at, "see where your
site loses customers", is now covered without adding tracking: `00-hq/tools/checkout_dropoff.mjs`.

## The five, checked (GitHub numbers from the GitHub search API, 23 Dec 2026 ~06:00 UTC)

| # | Reel says | Real source | Stars · licence · last push | Free? (vendor page + 2nd source) | Kalpa today | Verdict |
|---|---|---|---|---|---|---|
| 1 | Perplexity: live research across the internet | https://github.com/perplexityai/modelcontextprotocol (official; npm `@perplexity-ai/mcp-server` 1.5.0) | 2,713 · MIT · 2026-12-22 | **No.** Perplexity's pricing page lists Search API at $5 per 1,000 requests and no free tier ([docs.perplexity.ai](https://docs.perplexity.ai/getting-started/pricing)); GetAIPerks (May 2026) says only Pro subscribers ($20/mo) get $5/mo of API credit, plus one-time trial credit | Same job done free: Firecrawl search (connector), Claude's web search, and the free-model research agents (DELEGATE.md) | **TRY LATER** (unchanged, TOOLKIT #41): only if Akhil chooses to pay |
| 2 | Firecrawl: read any website, grab brand assets, research competitors | https://github.com/firecrawl/firecrawl (engine) · https://github.com/firecrawl/firecrawl-mcp-server (MCP; npm `firecrawl-mcp` 3.47.0) | 223,202 · **AGPL-3.0** · 2026-12-22 · MCP 8,129 · MIT | **Yes, 1,000 credits a month**, no card (firecrawl.dev/pricing, copy of 22 Dec); a May 2026 dev.to teardown said 500, so the free amount has gone up. 1 credit per page, 2 per 10 search results | **Already connected** (CONNECTORS.md, since Nov) and used for research; our free credits ran out on at least two December days (task notes). Free fallback: Scrapling (TOOLKIT #1, BSD, GitHub Actions) | **ADOPT (in use).** New: its `branding` output (colours, fonts, logo of a page) for competitor teardowns. Never copy Firecrawl's AGPL code into a sold product (CLAUDE.md rule 3); using the hosted service is fine |
| 3 | PostHog: shows where your site loses customers | https://github.com/PostHog/posthog (MCP lives in `services/mcp`; hosted at mcp.posthog.com) | 41,736 · MIT outside `ee/` · 2026-12-22 | **Yes:** 1M events, 5,000 replays, 1M flag requests a month, no card; the MCP server itself is free (posthog.com/pricing, copy of 23 Dec); Schematic and Userpilot pricing write-ups agree on the 1M free events | **Connected** (project 309944, EU). Used by Tab Lifeboat (opt-in insights, uninstall form) and the gold bot feed. **Not on the Kalpa site:** privacy.html and cookies.html promise "no tracking or analytics tools" and "we will ask you first" (A270 still open) | **ADOPT (in use).** For "where we lose buyers" we do not add tracking: see the drop-off tool below. A270 stays a separate yes/no for Akhil, because it changes a public promise |
| 4 | Playwright: Claude clicks through websites and fills in forms | https://github.com/microsoft/playwright-mcp (npm `@playwright/mcp` 0.0.88) | 41,357 · Apache-2.0 · 2026-12-23 | Yes, open source, no key | **ADOPT** since Oct (TOOLKIT #40); `.mcp.json` pins 0.0.83; CI uses `@playwright/test` for the 390 px tap sweeps on every site | Already better than the reel: we test every page the way a buyer taps it. Pin bump 0.0.83 → 0.0.88 is optional, not needed |
| 5 | Composio: connect every other app in one go | https://github.com/ComposioHQ/composio (npm `@composio/core` 0.36.0) | 31,722 · MIT · 2026-12-23 | Free "Hobby" plan: 100,000 tool calls a month, no card (composio.dev/pricing); an Activepieces write-up (7 Dec 2026) could not confirm the free numbers | Not used. Kalpa's app glue is n8n on our own Oracle server (free) plus Claude's own connectors; Zapier is connected but unused | **SKIP.** Composio keeps the sign-in tokens of every app you link. In May 2026 an attacker reached its internal systems: ~0.3% of connections leaked, including 5,001 GitHub connections, and 5,241 API keys were possibly exposed (Composio's own write-up, 21 Oct 2026; also Material Security "one token, 10,242 doors" and Nango's incident notes). It has since rebuilt its key storage, but one hub holding every key is the risk we avoid by self-hosting n8n |

Sources read 23 Dec 2026: firecrawl.dev/pricing; docs.perplexity.ai/getting-started/pricing; getaiperks.com Perplexity API
credits (8 May 2026); posthog.com/pricing; composio.dev/pricing and /updated-pricing; activepieces.com Composio pricing
(7 Dec 2026); composio.dev "How Composio rebuilt credential security after May 2026"; search results for Material Security,
Nango and Hyperagent incident posts; dev.to Firecrawl pricing teardown (27 May 2026); npm registry versions.

## What changed in this PR
- **`00-hq/tools/checkout_dropoff.mjs` (+ 7 tests):** the reel's PostHog idea without tracking anyone. Every buy button
  already makes a Razorpay order first, and Razorpay keeps whether the buyer closed checkout, tried and failed, or paid.
  The tool reads those orders (read-only GET), counts them per product, keeps test orders (example.com emails, "test"
  receipts) apart, and never prints an email, name, phone or ID. It runs in `ceo-autopilot.yml` and skips itself until a
  Razorpay key is in GitHub secrets.
- **Real numbers today (read through the Razorpay connector, 23 Dec 2026):** 3 orders ever, all owner tests: 1 paid
  (the 18 Dec ₹199 test, refunded), 2 checkout-only tests. So no real buyer has reached checkout yet: today the loss is
  before the buy button (visitors), not inside checkout.
- TOOLKIT rows 59 (Firecrawl) and 60 (Composio) and a 23 Dec recheck line; CONNECTORS.md recheck.

## For Akhil (optional)
- To run the drop-off count daily without Claude: add the site's Razorpay key as GitHub secrets `RAZORPAY_KEY_ID` and
  `RAZORPAY_KEY_SECRET` (laptop, 3 min). Trade-off: a Razorpay API key can do more than read (for example refunds), and
  the repo is public; GitHub does not give secrets to pull requests from forks, and the tool only reads. With 0 real
  checkouts so far, waiting is fine; Claude can run the same count through the Razorpay connector when asked.
- Perplexity: only if you choose to pay for its API; nothing needs it today.
