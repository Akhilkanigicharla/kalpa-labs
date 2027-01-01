# OW-first-eng-backend · Backend engineer (Engineering): What happens to a paid order when the video job fails

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-01T03:54:40Z · status: waits for the free editor (closer.py)_

**Assumptions**
- Order status is stored in a persistent database.
- `ms-status.mjs` reads this database to report progress to the user.
- `ms-claim.mjs` requires a "complete" status to grant video access.

**Failure Trace**
- **Job Execution Failure**
  - Function: `worker.py` (line UNVERIFIED).
  - If the video generation process crashes or hits an error, the specific logic for updating the order state to "failed" is UNVERIFIED.
- **Status Reporting**
  - Function: `ms-status.mjs` (line 414).
  - This function checks the current order state. If the worker fails without updating the database, this function will continue to return the last known state—likely "pending"—to the user.
- **Claiming Process**
  - Function: `ms-claim.mjs` (line UNVERIFIED).
  - The claim process relies on the job being finished. If the status is never updated to "complete" due to a worker failure, the claim will not proceed.

**The Waiting Buyer**
A buyer is left waiting with no message in the following case:
- The `worker.py` (line UNVERIFIED) fails to trigger a state change or a notification.
- `ms-status.mjs` (line 414) reports a stale "pending" status.
- No logic for failure-based notifications (e.g., Telegram or email) is visible in the provided files.

The buyer sees "processing" until they manually reach out.
