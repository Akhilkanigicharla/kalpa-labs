# R-b2-security-20261208 · Weekly security + engineering review of 02-jobcard (from its eng-check)

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b) · 2026-12-08T07:21:06Z · status: needs Akhil/Claude review_

**Weekly Security & Engineering Review – 02‑jobcard**  
*(focused on items that are missing, vague, or lack test‑backed evidence)*  

| # | Risk (one‑line) | Exact Fix | Test that proves it |
|---|----------------|-----------|----------------------|
| 2 | **Rate‑limiting is only “auto PASS” – no proof that the limit actually blocks abusive callers.** | Add an explicit unit test that sends > 10 requests/second to `jobcard.js` and asserts a 429 response after the configured threshold. | Run the test in CI (`npm run test:rate‑limit`) and verify the CI log shows “received 429 after X requests”. |
| 5 | **Authentication claim (“no token in localStorage, JWT verified”) has no automated verification.** | Write an integration test that logs in via Supabase OTP, then checks the browser storage (via `jsdom` or Playwright) for the absence of `localStorage` keys and the presence of an `HttpOnly` cookie. | CI step `npm run test:auth‑storage` must fail if any token appears in `localStorage` or if the cookie lacks `Secure; HttpOnly; SameSite=Strict`. |
| 6 | **Authorization (RLS) is marked “done” but no test confirms row‑level security is enforced.** | Add a Supabase‑client test that attempts to read another technician’s job‑card using a regular user token and expects a 403. | `npm run test:rls‑enforce` should produce “403 Forbidden” for cross‑technician reads. |
| 7 | **Input validation is vague – “no input length cap” is a missing safeguard for large payloads.** | Impose a hard limit (e.g., 2 KB for JSON bodies, 16 MB for voice notes) in `jobcard.js` and `reminders.js`, returning 413 if exceeded. | Unit test that posts a 3 KB JSON payload and a 20 MB voice file, expecting 413 responses (`npm run test:input‑caps`). |
| 9 | **Error handling is described as “done” but there is no test that user‑facing messages are safe and non‑leaking.** | Create an end‑to‑end test that forces a server error (e.g., mock Supabase outage) and asserts the UI shows a generic “Something went wrong, try again later” message and that no stack trace appears in the response body. | `npm run test:error‑ui` must confirm the response body contains only the generic string and that logs contain the original error. |
| 13 | **Backups are listed as “built” but the schedule, encryption, and retention are unverified.** | Add a CI‑only verification script that (a) reads the GitHub Actions artifact list for the nightly `pg_dump`, (b) checks the file name contains a timestamp, (c) runs `gpg --list-packets` to confirm AES‑256 encryption, and (d) asserts at least 7 daily artifacts exist. | `npm run test:backup‑verify` should succeed only when all three conditions are met; CI should fail otherwise. |
| 1 | **Content‑Security‑Policy row is truncated (“style‑src ‘self’ ‘uns”) – the policy is incomplete and not tested.** | Define a full CSP in `netlify.toml` (e.g., `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:`) and add a Cypress test that loads the page and asserts the `Content‑Security‑Policy` header matches the exact string. | `npm run test:csp‑header` must read the response header and compare it to the expected policy; CI fails on any mismatch. |

**Status:** All seven items are **NEEDS WORK** until the fixes are merged and the corresponding tests pass in the CI pipeline.
