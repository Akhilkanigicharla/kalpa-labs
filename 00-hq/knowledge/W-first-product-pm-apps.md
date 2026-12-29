# W-first-product-pm-apps · Product manager, apps and micro-apps (Product): Kalpa QR Pro: what must be true before it goes on sale

_Agent: Kavi · model qwen/qwen3.8-27b · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-29T03:21:44Z · status: waits for the free editor (closer.py)_

**Question:** What must be true before Kalpa QR Pro goes on sale?

**Source:** `08-microapps/qr/README.md`

| Item | Status | Owner |
| :--- | :--- | :--- |
| Pro prices approved and catalog updated (`on_sale: true`) | Not done | Akhil |
| Short domain selected and configured | Not done | Akhil |
| D1 database created | Not done | Akhil |
| `CLOUDFLARE_*` and `QR_ADMIN_TOKEN` secrets created | Not done | Akhil |
| Phishing.Database maintainers confirm list use in paid product | Not done | Akhil |
| `dynamic.html` served from `kalpalabs.dpdns.org/qr/` | Not done | Akhil |
| Deploy command ("go") given | Not done | Akhil |
| Tests passing (`npm test`, browser tests) | Built | Akhil |
| Worker and dashboard code complete | Built | Akhil |
| Runbook (`kalpa-qr.md`) written | Built | Akhil |

**Acceptance**
- [ ] `08-microapps/qr/README.md` lists all 7 "Not done" items as "Done".
- [ ] Catalog file shows `qr-pro-*` with `on_sale: true`.
- [ ] `https://kalpalabs.dpdns.org/qr/` serves `dynamic.html` and loads without CSP errors.
- [ ] `npm test` and `npm run test:browser` pass in CI.
- [ ] Phishing.Database maintainer confirmation is logged in the repo.

**RECOMMEND:** Wait for Akhil to complete the 7 items in the "Not done" column. The code is built and tested, but deployment and sale are blocked by Akhil's decisions and infrastructure setup.
