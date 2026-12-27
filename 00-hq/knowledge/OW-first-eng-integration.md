# OW-first-eng-integration · Integration engineer (Engineering): What is left before Tab Lifeboat Pro can take a payment

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T03:25:07Z · status: waits for the free editor (closer.py)_

Assumptions:
- The "five payment functions" refers to the logic spread across the three provided .mjs files and the business rules in BUSINESS.md.
- Netlify is the hosting environment for these functions.

Built
- tlb-buy.mjs: Handles payment session creation.
- tlb-webhook.mjs: Processes payment confirmation from the provider.
- tlb-key.mjs: Manages Pro license key issuance and verification.
- BUSINESS.md: Defines the payment flow and tier logic.

Test Proofs
- UNVERIFIED: No test files or test results were provided in the source files.

Missing Settings
- Payment gateway API keys in Netlify environment variables.
- Webhook signing secret in Netlify environment variables.
- Specific Plan IDs from the payment provider.
- Production endpoint URL for the webhook.

Responsible
- Akhil: Must provide API keys and configure Netlify environment variables.
