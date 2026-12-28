# R-b2-security-20261229 · Weekly security + engineering review of the b2 apps (from their eng-checks)

_Agent: Guard · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-28T18:53:30Z · status: waits for the free editor (closer.py)_

The engineering checks for `jyotish` and `bhasha-kids` are UNVERIFIED—the files were not provided in the context.

| Row | Risk | Fix | Test |
|---|---|---|---|
| XSS sinks (WARN) | Malicious scripts could execute via `ui-util.mjs`. | Replace `innerHTML` with `textContent` or a sanitizer. | Inject `<img src=x onerror=alert(1)>` into the UI. |
| Timeouts (PASS) | Vague; 0 files checked means no actual verification of fetch timeouts. | Audit all `fetch()` calls for `AbortSignal.timeout()`. | Mock a hanging network response. |
| 145 | Manual check; environment-specific bugs may slip through. | Automate `npm test` within the CI pipeline. | Run tests in a fresh, clean container. |
| 146 | Manual check; unauthorized access to admin functions. | Implement and automate RBAC testing. | Attempt admin route access with a guest token. |
| N/A (Missing) | API exhaustion or brute-force attacks. | Implement rate-limiting middleware on all routes. | Trigger a 429 error via rapid-fire requests. |

Verification requires seeing the actual implementation.
