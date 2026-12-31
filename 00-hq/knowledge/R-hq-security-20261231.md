# R-hq-security-20261231 · Weekly code security review of the site chat function (Thursday)

_Agent: Probe · model gemma-4-31b-it · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T03:55:21Z · status: waits for the free editor (closer.py)_

Finding 1: 00-hq/site/netlify/functions/chat.mjs, handle function, medium, attacker sends huge history array to inflate token costs, slice body.history to MAX_HISTORY.
Finding 2: 00-hq/site/netlify/functions/chat.mjs, SYSTEM prompt, low, attacker uses prompt injection to bypass rules, use a more restrictive model configuration.

Checked and fine: secrets, output escaping, money paths, rate limits, error leaks, headers.
