# "What a hacker tries on your vibe-coded app": 14 tests across Kalpa Labs (12 Dec 2026)

Source: a reel checklist Akhil shared on 12 Dec 2026 (screenshot). Applied to every world on `main`, the unmerged kit
checkout branch `fix/kits-sale-ready`, the live site kalpalabs.dpdns.org (safe GET checks only) and all 64 branches' git history.
P = passes, F = failed and fixed in this PR, O = open (needs Akhil or a deploy), – = not applicable.

| # | Test | HQ site + chat (live) | Kit checkout (branch) | Tracker | BotBhai | Telugu Deals | Agents / n8n | FinOps | Tab Lifeboat | QR + apps |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Type /admin | P (404, live) | – | – | P | – | O n8n dashboard webhook has no login (inactive) | P | – | – |
| 2 | Change the ID in the URL | – | P (order/payment ids checked server-side) | – | P (RLS on all 21 tables) | P (pay_ ids unguessable) | – | P (RLS) | – | – |
| 3 | API key in the browser | P | P (only the public key_id) | P | P | P | P | P | P (PostHog public key) | P |
| 4 | Edit the price | – | P (amount from catalog.json) | – | P | P (webhook checks amount) | – | P | – | P |
| 5 | Order -1 items | – | P (no quantity) | – | P | – | – | P | – | P |
| 6 | Fake a payment | – | P (HMAC + captured + amount) | – | P (admin-only paid) | P (webhook HMAC) | O WhatsApp feedback webhook unsigned (inactive) | – | – | – |
| 7 | Redeem it 100 times | P (12 msgs/min, 1 callback/request) | P (manual email delivery per payment id) | – | P | P (event id idempotent) | O n8n public chat no rate limit (old n8n path) | P | O Pro is a local flag (not sold yet) | – |
| 8 | Admin at signup | – | – | – | P | – | O LLM router admin login optional | P | – | – |
| 9 | Guess the login code | – | – | – | F fixed: /owner code tries capped | – | – | P | – | – |
| 10 | Prompt-inject your AI | P (one tool, server checks the lead) | – | – | P (fixed intents) | P (no model) | P (no tools; drafts reviewed) | – | – | – |
| 11 | Script in your username | P (404 echo + chat use textContent, live) | P (esc) | P | F fixed: webhook handshake echoed any text | P (Telegram plain text) | O lead alert fields not escaped in n8n save-site-lead | P | P | P |
| 12 | Upload a non-photo | – | – | P (backup import validated) | – | – | – | P (5 MB, type check) | – | P |
| 13 | .env in Git | P (2,529 commits, 64 branches: only fake test values) | P | P | P | P | P | P | P | P |
| 14 | Query your database | – | – | – | P (anon has no grants) | – | P | P | – | – |

Also fixed: Telugu Deals link tampering (test 2/11 for links): deal links must be on a store or affiliate host
(Amazon, Flipkart, Myntra, Ajio, EarnKaro, BankKaro, Cuelinks), with no user@host, port, IP, look-alike letters, quotes or generic shorteners.
`agents.yml` no longer pastes the `max` input into the shell line.
Open, low, parked: JobCard phone identity and free-card count (JobCard is parked).
