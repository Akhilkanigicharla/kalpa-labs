# Cloudflare at Kalpa Labs (22 Dec 2026)

Akhil, 22 Dec 2026: "given all the permissions in cloudflare so use it full potential".

## Which secret works today

Checked with a one-off GitHub Actions probe on 22 Dec 2026 (branch `diag/providers-2212`, read-only calls plus a few free
Workers AI test calls; it printed status codes only, never a token).

| Secret | Workers AI | Workers scripts | D1 | KV | Queues | Pages | Turnstile | Vectorize | R2 |
|---|---|---|---|---|---|---|---|---|---|
| `CLOUDFLARE_D1_TOKEN` (the one Akhil widened) | yes | yes | yes | yes | yes | yes | yes | yes | not enabled on the account |
| `CLOUDFLARE_API_TOKEN` (older) | **no** (10000 Authentication error) | yes | no | no | no | no | no | no | no |

So every job that calls Workers AI now reads `secrets.CLOUDFLARE_D1_TOKEN || secrets.CLOUDFLARE_API_TOKEN`.
`cf-timer-deploy.yml` keeps the older token (it only deploys a Worker, which that token can do).

## What Kalpa actually uses (trim the token to this)

| Permission (Account level) | Used by | Why |
|---|---|---|
| Workers AI: Read + Edit | `00-hq/agents/runner.py`, `closer.py`, map-story worker, autoship, promo autopilot, worlds-health | free model calls (chat, and later images, embeddings, translation) |
| D1: Edit | `00-hq/agents/d1_push.py` (live-rooms.yml) | CEO Room live tables in the `kalpa-live` database |
| Workers Scripts: Edit | `cf-timer-deploy.yml` (older token) | deploys the cf-timer Worker; cf-runner and the BotBhai webhook door are not deployed |

Nothing in the repo uses KV, Queues, Pages, Turnstile, Vectorize, R2, DNS, zones, billing, members or account settings
today. A token in a public repo's Actions that can do all of those is a bigger risk than needed: if any workflow ever
leaked it, it could change DNS or delete Workers. Akhil can edit `CLOUDFLARE_D1_TOKEN` in the Cloudflare dashboard
(My Profile, API Tokens) down to the three rows above whenever he is on his laptop; nothing here breaks when he does.

## Free services checked on Cloudflare's own pages (22 Dec 2026)

Sources: developers.cloudflare.com/workers-ai/platform/pricing, developers.cloudflare.com/workers/platform/pricing,
developers.cloudflare.com/ai-gateway/reference/pricing, cloudflare.com/plans/developer-platform. All limits are on the
Workers Free plan and reset at 00:00 UTC unless noted.

| Service | Free allowance | Card needed | Use at Kalpa |
|---|---|---|---|
| Workers AI | 10,000 neurons a day | no | **wired**: chat models in every route's fallback list; GLM 4.7 Flash and gpt-oss-20b added to the editor's backup judges |
| Workers | 100,000 requests a day, 10 ms CPU each | no | cf-timer (Oracle timer is the main clock now) |
| D1 | 5 M rows read, 100 k rows written a day, 5 GB | no | CEO Room live tables (in use) |
| KV | 100 k reads, 1 k writes a day, 1 GB | no | next: shared free-model usage counters, so worlds stop over-calling a capped model |
| Queues | 10,000 operations a day, 24 h retention | no | next: retry queue for failed agent calls |
| Vectorize | 30 M queried dimensions a month, 5 M stored | no | next: search over the 600+ knowledge drafts with `@cf/baai/bge-m3` embeddings |
| AI Gateway | core features free (analytics, caching, rate limiting) | no | next: cache repeated prompts in front of Workers AI; needs one gateway created |
| Turnstile | free (one widget already exists) | no | bot check on buy and contact forms |
| R2 | 10 GB-month free, but the account asks for it to be enabled in the dashboard | likely (enabling R2 asks for a payment method) | **not used** (Akhil: free only, no card) |
| Workflows | 3,000 steps a day | no | the account answered "not entitled"; not used |

## Workers AI models the account can call (model list, 22 Dec 2026)

Tested and answering: `@cf/openai/gpt-oss-120b`, `@cf/openai/gpt-oss-20b`, `@cf/zai-org/glm-4.7-flash`,
`@cf/google/gemma-4-26b-a4b-it` (chat), `@cf/baai/bge-m3` (embeddings), `@cf/black-forest-labs/flux-1-schnell` (images).

Listed but not yet tested: `@cf/ai4bharat/indictrans2-en-indic-1B` (English to Telugu/Hindi and other Indian languages:
a free check for the kits' and BotBhai's Telugu), `@cf/deepseek-ai/deepseek-v4.1-flash-*` (Chinese open model),
`@cf/openai/whisper-large-v3-turbo` (speech to text), `@cf/deepgram/aura-2-en` (text to speech, English),
`@cf/black-forest-labs/flux-2-klein-4b` (images), `@cf/moondream/moondream3.1-9B-A2B` (reads images),
`@cf/baai/bge-reranker-base` (reranking). Each costs neurons from the same 10,000 a day, so bulk image or speech jobs
should stay small.
