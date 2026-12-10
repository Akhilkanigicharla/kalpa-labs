# R-b5-security-20261211 · Weekly security + engineering review of 05-deals (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b) · 2026-12-10T18:52:35Z · status: needs Akhil/Claude review_

**Weekly security + engineering review – 05‑deals (eng‑check)**  

| # | Risk (one‑line) | Exact fix | Test that proves it |
|---|-----------------|-----------|----------------------|
| 2 | **Rate‑limiting missing → abuse/DDoS possible** | Add Cloudflare‑managed rate‑limit rules (e.g., 100 req/min per IP) on the “/api/*” endpoint or implement a token‑bucket in edge functions. | Run a script that sends 200 requests from a single IP and verify that the 101‑st request receives **429 Too Many Requests**. |
| 7 | **Input validation vague → malformed IDs or prices could slip through** | Enforce a strict schema (e.g., Zod or Joi) for every incoming deal payload: <br>• `deal_id` must match `/^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i` (UUID v4). <br>• `price` must be a positive integer ≤ 1 crore. <br>• `price_as_of` must be an ISO‑8601 datetime ≤ 24 h old. | Unit‑test the validator with a set of invalid payloads (bad UUID, negative price, stale timestamp) and assert that the request is rejected with **400 Bad Request**. |
| 9 | **Error handling not verified → crashes may expose stack traces** | Add a global error‑handling middleware in all server‑side scripts that catches exceptions, logs them (structured log), and returns a generic **500 Internal Server Error** page without stack details. | Trigger a known error (e.g., divide‑by‑zero in a test route) and confirm the response is a 500 page with no stack trace, while the log contains the error entry. |
| 13 | **Back‑up strategy UNVERIFIED → data loss risk** | Schedule a daily export of the Cloudflare KV store to an encrypted Cloudflare R2 bucket (or another off‑site storage) using a Cloudflare Worker that runs via a Cron Trigger. | After creating test entries in KV, run the backup worker, then delete the KV entries and restore them from the R2 dump; verify that the original data reappears unchanged. |
| 84 | **SSR​F unchecked → internal services could be accessed** | Whitelist outbound request domains (e.g., only `api.razorpay.com`, `*.cloudflare.com`) in the fetch wrapper; reject any URL that resolves to private IP ranges. | Attempt a fetch to `http://127.0.0.1:8080/` from the function and assert that the request is blocked and logs a “SSR​F attempt blocked” warning. |

*All fixes are actionable now; no “auto PASS” predictions are made.*
