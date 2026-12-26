# OW-first-eng-integration · Integration engineer (Engineering): What is left before Tab Lifeboat Pro can take a payment

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-26T08:33:55Z · status: waits for the free editor (closer.py)_

The gap—environment variables and dashboard sync.

Assumptions—
- Functions code-complete.
- Tests pass in mock environments.
- Two payment functions UNVERIFIED (only three files provided).

Checklist—
- `tlb-buy.mjs` | Built | Order ID generation | `RAZORPAY_KEY_ID` | Akhil
- `tlb-key.mjs` | Built | Key creation | Signing secret | Akhil
- `tlb-webhook.mjs` | Built | Payload parsing | `RAZORPAY_WEBHOOK_SECRET` | Akhil
- `04-extensions/BUSINESS.md` | Defined | Pricing logic | Feature-set lock | Akhil

Tab Lifeboat Pro—opens soon.
