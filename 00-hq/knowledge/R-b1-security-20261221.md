# R-b1-security-20261221 · Weekly security + engineering review of 01-botbhai (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-21T00:20:36Z · status: needs Akhil/Claude review_

**Weekly Security + Engineering Review – 01‑botbhai**  
*(Only rows that are missing, vague, or not backed by a concrete test are listed. All other PASS entries are left untouched.)*  

| # | Risk (one‑line) | Exact fix required | Test that proves the fix |
|---|----------------|--------------------|--------------------------|
| 14 | **Rate‑limit missing** – the `flow.js` webhook relies on the sender to throttle traffic. | Add a server‑side rate‑limit (e.g., 30 req/min per IP) using Netlify Functions middleware or a Cloudflare‑Workers rule. | Automated load test (e.g., k6 script) that sends 100 requests in 1 min and verifies HTTP 429 after the limit is reached. |
| 15 | **No input length validation** – `flow.js` accepts unlimited payloads, opening a DoS vector. | Enforce a maximum JSON body size (e.g., 2 KB) and reject larger requests with 413 Payload Too Large. | Unit test that posts a payload just under the limit (passes) and one just over the limit (expects 413). |
| 20 | **Rate‑limit vague** – `telegram.js` webhook again “rate set by sender”. | Implement a fixed per‑user rate‑limit (e.g., 20 messages / hour) inside the function, storing counters in Supabase or KV. | Integration test that simulates 25 messages from the same Telegram user and checks that the 21st‑25th responses are 429 or a throttling message. |
| 24 | **WhatsApp endpoint not live** – the repo shows a WARN but the service is parked (Company Facts). | Mark the WhatsApp webhook as **UNVERIFIED** until the number is activated; remove any production‑ready JWT suggestion. | No test can be run now; once the number is live, a health‑check endpoint must return 200 with a valid JWT‑protected response. |
| 35 | **Input caps missing** – `reminders.js` scheduled job accepts unlimited user‑supplied text. | Add a hard cap (e.g., 500 characters) on reminder content and sanitize before storage. | End‑to‑end test that creates a reminder with 600 chars and asserts the API returns 400 with “content too long”. |
| 52 | **Graceful‑degradation row cut‑off** – the description ends abruptly, status unknown. | Mark the entire “Graceful Degradation” check as **UNVERIFIED** until the full implementation is visible. | Once the code is available, a browser‑offline simulation (e.g., Chrome DevTools → “Offline”) must show a fallback UI and be captured in a screenshot test. |
| 13 | **XSS sink verification vague** – PASS is based on a manual review, no automated scan. | Run an automated static‑analysis scan (e.g., ESLint plugin security) across all client‑side scripts and fix any flagged `innerHTML`/`eval` usages. | CI pipeline test that fails if the scan reports any XSS‑related findings; a clean run proves the fix. |

**Status:** All rows above are flagged **NEEDS WORK** until the listed fixes are implemented and the corresponding tests pass.
