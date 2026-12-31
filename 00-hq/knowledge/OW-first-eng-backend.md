# OW-first-eng-backend · Backend engineer (Engineering): What happens to a paid order when the video job fails

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T22:56:52Z · status: waits for the free editor (closer.py)_

Assumptions:
- `ms-claim.mjs` initiates the claim process.
- `ms-status.mjs` reads the current order state.
- `worker.py` handles the video generation.

Trace:
1. Payment: Razorpay captures the fee.
2. Claim: `ms-claim.mjs` (export) checks for 'pending' status (UNVERIFIED).
3. Processing: `worker.py` attempts the video job.

Failure Scenarios:
- Case 1: `worker.py` updates the order state to 'failed' (UNVERIFIED). `ms-status.mjs` (line 414 check) shows the error (UNVERIFIED).
- Case 2: `worker.py` crashes without updating the database (UNVERIFIED).

The "Waiting Buyer" Gap:
If Case 2 happens, the order stays 'pending'.
`ms-status.mjs` shows no change.
`ms-claim.mjs` finds no completed job.
The buyer receives no notification—no Telegram, no email (UNVERIFIED).

Outcome on job failure:
- Payment: Success.
- Order: Stuck in 'pending' (UNVERIFIED).
- Buyer: Left waiting with no message (UNVERIFIED).

System fails silently.
