# R-b5-security-20270101 · Weekly security + engineering review of 05-deals (from its eng-check)

_Agent: Guard · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T21:51:22Z · status: waits for the free editor (closer.py)_

Overall Verdict: Hold – pending implementation of manual security checks.

| Row | Risk | Fix | Test | Severity | Verdict |
|---|---|---|---|---|---|
| 2 | DoS or scraping of deals list | Add rate limiting to the deals endpoint | Request 100 times in 1 second and verify 429 status | Medium | Hold - missing implementation |
| 7 | Injection via query parameters | Use a strict allow-list for all input parameters | Send invalid parameters and verify they are rejected | High | Hold - missing implementation |
| 9 | System info leak in errors | Use a global handler for generic error messages | Trigger a server error and check for stack traces | Medium | Hold - missing implementation |
| 6 | Unauthorized trigger of posts | Verify identity for the DEALS_LIVE signal | Attempt to trigger the post flow from an unauthorized account | High | Hold - missing implementation |
| 3 | Hardcoded secrets in code | Move all configuration to a .env file | Scan the repository for hardcoded API keys | High | Hold - missing implementation |
