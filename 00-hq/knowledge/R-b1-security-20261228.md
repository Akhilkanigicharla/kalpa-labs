# R-b1-security-20261228 · Weekly security + engineering review of 01-botbhai (from its eng-check)

_Agent: Guard · model @cf/openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 4/5 usefulness 4/5 complete 4/5 rules 4/5) · 2026-12-28T01:20:55Z · status: waits for the free editor (closer.py)_

**Weekly Security + Engineering Review – 01‑botbhai**  
*(Rows that are missing, vague, or not backed by a test – max 5 rows)*  

| # (as in eng‑check) | Risk (one‑line) | Severity | Exact Fix (code / config) | Test that proves the fix | Verdict |
|---|---|---|---|---|---|
| **14** – *Rate Limiting: 01‑botbhai/botbhai/core/functions/flow.js* (WARN) | No server‑side throttling; a flood can exhaust the webhook host. | **High** | Add an Express‑rate‑limit (or Netlify‑edge) middleware that caps calls to `/api/flow` at **30 req/min per IP** and returns **429 Too Many Requests** when exceeded. | Run a script that sends 100 POSTs/second to the flow endpoint; verify that after 30 requests the response is 429 and that normal traffic (<30 /min) still returns 200. | **hold** |
| **20** – *Rate Limiting: 01‑botbhai/botbhai/core/functions/telegram.js* (WARN) | Telegram webhook can be abused; no server‑side limit. | **High** | Re‑use the same rate‑limit middleware as for `flow.js` on the Telegram handler (`/api/telegram`) with **30 req/min per source IP** and log throttling events. | Simulate 100 rapid Telegram webhook calls; assert that responses switch to 429 after the limit and that a log entry “Rate limit exceeded – Telegram” appears. | **hold** |
| **24** – *Rate Limiting: 01‑botbhai/botbhai/core/functions/whatsapp.js* (WARN) | WhatsApp webhook is platform‑signed but still exposed; no throttling → possible DoS. | **High** | Insert a token‑bucket limiter (10 req/min per sender ID) inside `whatsapp.js`; reject excess with **429** and trigger an Ops alert (e.g., Slack webhook). | Fire 50 WhatsApp webhook calls in 10 seconds; confirm only the first 10 succeed (200) and the rest return 429, and that an alert is posted. | **hold** |
| **33** – *Data retention / erase* (partial) | Erase‑on‑request removes `reminder_log` but leaves `consents`, breaching DPDP “right to be forgotten”. | **Medium** | Extend the erasure routine to also purge `consents` after the statutory retention period (e.g., 30 days) and update the privacy page to reflect the full deletion flow. | Submit a data‑erasure request via the UI, wait the retention window, then query the datastore; both `reminder_log` **and** `consents` must be absent. | **hold** |
| **34** – *UI (owner view)* (partial) | 390 px tap test not executed; UI may break on small screens, but no test evidence. | **Low** | Add a Playwright test that loads the owner dashboard at **390 px width**, asserts no overflow, and that all interactive elements are reachable. | Run the CI job; the new test must pass with “no layout errors” and produce a screenshot showing correct rendering at 390 px. | **hold** |

**Evidence & Line‑Number Notes**  
- All row numbers (14, 20, 24, 33, 34) are taken from `01-botbhai/design/eng-check.md`.  
- Exact line numbers (e.g., L14) are **UNVERIFIED** because the repository view does not expose line‑by‑line positions for the table rows.  

**Overall Verdict:** hold – each finding requires the listed remediation and verification before the bot can be considered production‑ready.
