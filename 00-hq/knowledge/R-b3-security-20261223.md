# R-b3-security-20261223 · Weekly security + engineering review of 03-kits (from its eng-check)

_Agent: Guard · model @cf/openai/gpt-oss-120b · Vigil: PASS (gemini-3.5-flash-lite, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-22T21:41:29Z · status: waits for the free editor (closer.py)_

**Weekly security + engineering review – 03‑kits (eng‑check)**  

| # | Risk (one line) | Exact fix | Test that proves it |
|---|-----------------|-----------|---------------------|
| 1 | Single origin can go down → site outage. | Point the domain to Cloudflare’s free‑tier CDN (add CNAME, enable “Always Online” and “Auto Minify”). | Run `curl -I https://<domain>` from ≥ 3 different locations (e.g., webpagetest.org) and verify each response carries a different `cf-ray` header – proving traffic is served from multiple edge nodes. |
| 2 | Unchecked rapid writes can freeze the UI. | Wrap every `localStorage.setItem` / state‑save call in a 200 ms debounce (e.g., using `lodash.debounce`). | In an automated test script, fire 100 tick events in <1 s and assert the UI stays responsive and no “QuotaExceededError” appears in the console. |
| 3 | Missing proper 404/500 responses confuses users & hurts SEO. | Add a `_headers` file with `ErrorDocument 404 /404.html` (and a simple 404 page) so the static host returns 404 for unknown paths. | `curl -I https://<domain>/non‑existent` must return status 404 and the body should contain the custom 404 markup. |
| 4 | Tight retry loops on storage failures can drain battery. | Implement exponential backoff with jitter for retries of `navigator.storage.persist()` and IndexedDB opens (e.g., 100 ms × 2ⁿ + random ≤ 50 ms). | Mock a storage‑quota error in a Jest test, trigger the retry logic, and verify the delays follow the backoff pattern (100 ms, 200 ms, 400 ms …). |
| 5 | Out‑of‑date npm packages may contain known CVEs. | Run `npm audit --production`, upgrade any vulnerable dependencies, and add a free GitHub Action that runs `npm audit` on every push and fails on high/critical findings. | After the upgrade, `npm audit` must report **0** high or critical vulnerabilities; the CI badge should show “passing”. |

*All fixes use only free tools (Cloudflare free tier, npm audit, open‑source test frameworks). No server‑side rate‑limiting or DB load‑testing is required because the tracker is a pure client‑side app.*
