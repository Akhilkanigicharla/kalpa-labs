# W-first-product-pm-apps · Product manager, apps and micro-apps (Product): Kalpa QR Pro: what must be true before it goes on sale

_Agent: Kavi · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-28T21:53:32Z · status: waits for the free editor (closer.py)_

Success metric: First paid Pro subscription.

| Status | Requirement | Owner |
| :--- | :--- | :--- |
| Built | Worker, D1 redirects, Owner dashboard, Re-scan tool, Runbooks | Dev |
| Tested | 58 D1 tests, 390px browser tests, CI pipeline | Dev |
| Decided | Prices: ₹199/30 days, ₹1,499/year ($5/$39 abroad) | Akhil |
| Sir's Action | Short domain, D1 database, Secrets, Deploy command | Akhil |
| Sir's Action | Hosting `dynamic.html` at `/qr/`, Phishing.Database confirmation | Akhil |

### Acceptance
- Short domain redirects to D1.
- Dashboard loads at `/qr/`.
- Payment unlock triggers Pro features.
- Nightly re-scan runs.
- CI pipeline passes.
