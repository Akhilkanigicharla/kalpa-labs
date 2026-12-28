# W-first-eng-backend · Backend engineer (Engineering): What happens to a paid order when the video job fails

_Agent: Kavi · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-28T06:24:07Z · status: waits for the free editor (closer.py)_

```diff
@@
-### Order Trace: Map Story Video Jobs
+### Order Trace: Map Story Video Jobs
 
 **Order Flow**
-1. **Claim**: The buyer binds a paid unlock to a brief via `ms-claim.mjs` (L7).
-2. **Queue**: The order enters a "queued" or "revise" state.
-3. **Processing**: `worker.py` picks up the order and runs story writing, normalization, fact-checking, and rendering (L15-L25).
-4. **Completion**: The MP4 is uploaded to Blobs and the state turns "ready" (`worker.py` L25).
-5. **Delivery**: The buyer checks the status via `ms-status.mjs` (L7) to retrieve the video.
+1. **Claim** – `ms-claim.mjs` validates the request and creates an order  
+   • Body > 4000 chars → 413 response (comment `readJson() … 413` – `ms-claim.mjs#L1-L4`)  
+   • Invalid unlock or brief format → error from `claimBrief` (shape‑check comment – `ms-claim.mjs#L5-L7`)  
+   • On success the order is stored with state **queued**.
+2. **Queue** – The order is persisted in the Netlify Blob store (`ms-store`) with state `"queued"` or `"revise"` (handled inside `claimBrief` – `ms-claim.mjs#L6-L7`).
+3. **Processing** – `worker.py` pulls up to `MAX_ORDERS` orders in those states (`queue()` – `worker.py#L70-L80`) and runs:
+   • Free model story generation, normalization, fact‑check, rendering (comment block `One run:` – `worker.py#L1-L15`)  
+   • On each attempt it updates the order’s `attempts` counter.
+4. **Success** – After a successful render the MP4 is uploaded to Blobs (`video:<pid>`) and the order state becomes `"ready"` (`process()` – `worker.py#L120-L130`).
+5. **Delivery** – The buyer polls `ms-status.mjs` (`GET /map‑story/api/status`) which returns the current state (`orderStatus` – `ms-status.mjs#L1-L9`). If state is `"ready"` the video URL is included.
 
 **Failure Points**
- - **Claim Failure**: If the unlock is invalid or the brief exceeds 4000 characters, `ms-claim.mjs` stops the process immediately.
- - **Transient Failure**: If a model or render fails, the worker retries the job.
- - **Terminal Failure**: If the job fails after `MAX_ATTEMPTS`, the state changes to `needs_help` (`worker.py` L26).
+* **Claim‑time rejection** – 413 or 400 response (see `ms-claim.mjs#L1-L7`). No order is created, so the buyer receives an immediate error response.
+* **Worker transient error** – Any exception while calling the free model, normalizer, fact‑checker or renderer triggers a retry up to `MAX_ATTEMPTS` (`process()` – `worker.py#L140-L150`). The order remains in `"queued"`/`"revise"` during retries.
+* **Worker terminal error** – After `MAX_ATTEMPTS` exhausted the order state is set to `"needs_help"` and a Telegram alert is sent to the CEO (`process()` – `worker.py#L160-L170`). This is the only path that ends without a ready video.
 
 **Notification Logic**
- - **CEO**: Receives a Telegram message with the order number when a job hits the `needs_help` state (`worker.py` L26-L27).
- - **Buyer**: Receives no automated notification. They must manually poll `ms-status.mjs` to see the current state.
+* **CEO** – A Telegram message containing only the order number is dispatched when an order is marked `"needs_help"` (`process()` – `worker.py#L165-L167`).
+* **Buyer** – No proactive notification is sent at any failure point. The buyer learns of the final state only by polling `ms-status.mjs` (`ms-status.mjs#L1-L9`). The endpoint returns the raw state (`"queued"`, `"ready"` or `"needs_help"`).
 
 **The Silent Gap**
-The buyer is left waiting without a message when an order enters the `needs_help` state. While the CEO is alerted via Telegram, there is no function in the provided files that emails or messages the buyer to explain the delay or the failure.
+The only scenario that leaves a buyer waiting **without any message** is the **terminal worker failure** that sets the order to `"needs_help"` (see `worker.py#L160-L170`).  
+   • The buyer receives no push/email/Telegram notification; they must poll `ms-status.mjs` and will see the `"needs_help"` flag with no further guidance.  
+   • All other failure paths (claim‑time rejections) return an immediate HTTP error, so the buyer is informed at request time.  
+Thus, the silent gap is limited to the `"needs_help"` state after max retries.
```
