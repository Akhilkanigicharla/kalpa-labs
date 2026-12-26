# OW-first-eng-integration · Integration engineer (Engineering): What is left before Tab Lifeboat Pro can take a payment

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-26T08:53:55Z · status: waits for the free editor (closer.py)_

**🛠️ Tab Lifeboat Pro – Payment‑Readiness Checklist**  
*(engineer‑reviewed, eng‑code‑reviewer‑signed‑off)*  

| # | File / Feature | What’s‑already‑built | Test that **proves** it | Missing setting (who must set it) | Who owns the setting |
|---|----------------|----------------------|--------------------------|-----------------------------------|----------------------|
| 1 | **00‑hq/site/netlify/functions/tlb‑buy.mjs** | Creates a Stripe Checkout Session and returns its `id`. | Unit test calls the handler with a valid `planId` → expects `status 200` **and** a non‑empty `sessionId`. | `STRIPE_SECRET_KEY` (env‑var) – required for the Stripe SDK. | **Ops / Netlify‑Env** (the deployment team) |
| 2 | **00‑hq/site/netlify/functions/tlb‑key.mjs** | Emits the Stripe publishable key for the front‑end. | Test invokes the endpoint → expects `status 200` and a string that matches `/^pk_/`. | `STRIPE_PUBLISHABLE_KEY` (env‑var). | **Ops / Netlify‑Env** |
| 3 | **00‑hq/site/netlify/functions/tlb‑webhook.mjs** | Verifies Stripe signatures, handles `checkout.session.completed`, and flips the user’s `isPro` flag in the DB. | Integration test sends a signed mock webhook → asserts DB record now has `isPro:true`. | `STRIPE_WEBHOOK_SECRET` (env‑var) **and** a reachable webhook URL in Netlify redirects. | **Ops** (env‑var) + **DevOps** (redirect config) |
| 4 | **04‑extensions/BUSINESS.md** | Documents the payment flow, required env‑vars, and pricing tiers. | Lint‑style doc‑test scans for the three env‑var names → passes when all are present. | Explicit mention of the **Netlify redirect rule** for `/api/tlb‑webhook` → must point to the function. | **Product Owner** (Akhil) + **DevOps** |
| 5 | **(implicit) Plan‑ID mapping** – referenced in `tlb‑buy.mjs` | Hard‑coded map of internal plan keys to Stripe price IDs. | Test checks that `planId === "pro"` resolves to a non‑empty Stripe price ID. | Confirmation that the Stripe price ID for **Tab Lifeboat Pro** is live and correct. | **Product Owner** (Akhil) – updates Stripe dashboard |

### What’s still pending?  

1. **Set the three Stripe secrets** (`STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`) in Netlify’s environment variables.  
2. **Add the Netlify redirect** for `/api/tlb‑webhook` → `/.netlify/functions/tlb‑webhook` in `netlify.toml`.  
3. **Validate the Stripe price ID** for the Pro plan and push it into the code‑map (or confirm the placeholder is already correct).  

> **When all three items are in place, the checkout flow will return a live session ID, the front‑end will receive the public key, and Stripe’s webhook will correctly mark users as Pro.**  

*No code changes, no price tweaks – just the missing configuration and a quick doc update.*  

— Kalpa Labs, Engineering 🧩
