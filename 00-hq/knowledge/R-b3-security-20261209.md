# R-b3-security-20261209 · Weekly security + engineering review of 03-kits (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b) · 2026-12-08T20:58:08Z · status: needs Akhil/Claude review_

**🧐 Reality‑Check – Rows that are still vague or un‑tested (max 5)**  

| # | Risk (one‑liner) | Exact fix (what to change / add) | Test that proves it |
|---|------------------|----------------------------------|----------------------|
| **1** | *No load‑balancing means a traffic spike can knock the static site offline.* | Mark the item **“Not relevant – static host”** *or* configure a CDN edge‑load‑balancer (e.g., Cloudflare Load Balancing) and add the required DNS records. | Run a simple load‑test (k6 or hey) against the public URL with 200 RPS for 30 s; verify ≤ 2 % error responses and stable latency. |
| **2** | *Without rate‑limiting a malicious script could hammer the origin, exhausting bandwidth.* | Add a CDN‑level rate‑limit rule (e.g., Cloudflare “Rate Limiting” → 100 req / min per IP) and document it in `web/_headers` as a comment. | Issue 150 requests from a single IP in < 10 s; expect HTTP 429 for the excess and confirm the header `Retry‑After` is present. |
| **3** | *Environment‑variable leakage could expose build‑time secrets in the client bundle.* | Ensure the build pipeline strips all `process.env.*` references from the final JS (e.g., using `DefinePlugin` with empty values) and add a “no‑env‑in‑bundle” check to CI. | Scan the built `bundle.js` with `grep -i "process.env"`; the scan must return **no matches**. |
| **19** | *Missing exponential back‑off makes repeated fetch failures flood the network and drain battery.* | Wrap every `fetch()` call in a retry helper that backs off (e.g., 200 ms → 400 ms → 800 ms) and caps at 3 attempts. | Simulate a 500 ms network timeout (using Chrome DevTools → “Offline/Throttling”) and verify the helper retries exactly 3 times with the expected delays (log timestamps). |
| **33** | *Unchecked third‑party dependencies may carry known CVEs that attackers can exploit.* | Run `npm audit --audit-level=high` (or `pip‑audit` for Python) in CI; fail the pipeline on any findings and update vulnerable packages. | CI job logs show “npm audit PASS” with **0 high‑severity** findings; a failing audit would block the merge. |

*All other rows either already have concrete evidence (e.g., #27 HTTPS / TLS) or are correctly marked “Not relevant” / “Manual (future)” per Vigil’s guidance.*
