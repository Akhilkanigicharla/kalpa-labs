# OW-first-eng-integration · Integration engineer (Engineering): What is left before Tab Lifeboat Pro can take a payment

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T08:22:23Z · status: waits for the free editor (closer.py)_

Assumptions:
- The `.mjs` files follow standard Netlify function patterns for payment integration.
- `BUSINESS.md` contains the logic but not the technical secrets.
- Akhil manages financial accounts and API keys.

Checklist for Tab Lifeboat Pro payment readiness:

1. API Keys (UNVERIFIED) — `tlb-buy.mjs` — Akhil
2. Webhook Secret (UNVERIFIED) — `tlb-webhook.mjs` — Akhil
3. Key Storage Config (UNVERIFIED) — `tlb-key.mjs` — Engineering
4. Gateway Account Activation (UNVERIFIED) — `BUSINESS.md` — Akhil
5. Netlify Env Variables (UNVERIFIED) — All functions — Engineering
