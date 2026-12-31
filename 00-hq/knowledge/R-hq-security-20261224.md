# R-hq-security-20261224 · Weekly code security review of the site chat function (Thursday)

_Agent: Probe · model gemma-4-26b-a4b-it · Vigil: PASS (@cf/openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-25T00:21:09Z · status: waits for the free editor (closer.py)_

Assumptions.
The client sends the history array.
The model responds to prompt injection.

Findings.
chat.mjs, handle, Medium, Malicious history might trick the AI (UNVERIFIED), Validate history roles and content.
chat.mjs, SYSTEM prompt, Medium, Prompt injection could bypass rules (UNVERIFIED), Use stronger delimiters.
chat.mjs, json, Low, Missing X-Content-Type-Options header, Add nosniff to the json helper.
chat.mjs, cleanClientError, Low, Regex might cause ReDoS on long strings (UNVERIFIED), Limit input length before regex.

Checked and fine: Secrets, rate limits, and error leaks.
