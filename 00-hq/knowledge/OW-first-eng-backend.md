# OW-first-eng-backend · Backend engineer (Engineering): What happens to a paid order when the video job fails

_Agent: Kalpa · model gemini-3.8-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-29T10:21:48Z · status: waits for the free editor (closer.py)_

### Assumptions
1. Map Story made-for-you video orders use Netlify serverless functions (`00-hq/site/netlify/functions/ms-claim.mjs`, `00-hq/site/netlify/functions/ms-status.mjs`) alongside a background worker (`08-microapps/map-story/service/worker.py`) [UNVERIFIED].
2. The specific internal logic of `08-microapps/map-story/service/worker.py`, `00-hq/site/netlify/functions/ms-claim.mjs`, and `00-hq/site/netlify/functions/ms-status.mjs` beyond visible exports and basic checks is not fully present in the workspace context and is marked [UNVERIFIED].
3. Client-side polling and status rendering details are not fully visible in the provided files and are marked [UNVERIFIED].

---

### Failure Trace: When a Paid Video Job Fails

#### 1. Claim verification fails before processing begins
* **Where:** `00-hq/site/netlify/functions/ms-claim.mjs` (visible export handler)
* **What happens:** The claim function parses incoming request parameters [UNVERIFIED]. If payload validation fails, required parameters are absent, or lock acquisition fails, the handler responds with an HTTP error [UNVERIFIED].
* **Who is told:** The calling client receives the HTTP response status code [UNVERIFIED]. No automated external alert or notification is confirmed by visible code [UNVERIFIED].
* **Buyer impact:** The frontend receives an error response [UNVERIFIED]. Whether an explicit error message displays to the buyer is not confirmed in visible code [UNVERIFIED].

#### 2. Status polling query fails or is rejected
* **Where:** `00-hq/site/netlify/functions/ms-status.mjs` (visible URL length check: HTTP 414 check)
* **What happens:** If the client submits a request with an excessively long URI, the function returns HTTP 414 (URI Too Long). If the order record is missing or invalid, an HTTP error status is returned [UNVERIFIED].
* **Who is told:** The polling client receives the HTTP status code. No notification is dispatched to operations or support [UNVERIFIED].
* **Buyer impact:** Polling fails [UNVERIFIED]. If the client application does not handle the error response, the buyer may remain on an active polling interface [UNVERIFIED].

#### 3. Worker crashes during render execution
* **Where:** `08-microapps/map-story/service/worker.py` (worker process loop) [UNVERIFIED]
* **What happens:** The background worker picks up a claimed order to generate video frames [UNVERIFIED]. If an unhandled exception occurs (such as process termination, memory fault, or rendering failure), the worker process exits without completing the job [UNVERIFIED].
* **State mutation:** If the crash bypasses error-handling routines, the order state record is not updated to a failed state [UNVERIFIED].
* **Who is told:** Uncaught traceback logs remain local to the worker execution environment [UNVERIFIED]. No automated message is sent to operations or the customer [UNVERIFIED].
* **Buyer impact:** The order status remains in a pending or claimed state [UNVERIFIED].

---

### Which Case Leaves the Buyer Waiting With No Message?

The worker crash case: **Worker crash during rendering (`08-microapps/map-story/service/worker.py`) [UNVERIFIED]**.

If `worker.py` crashes on an unhandled exception without writing a terminal state:
1. The stored job state remains in a non-terminal progress state [UNVERIFIED].
2. Subsequent polling requests to `00-hq/site/netlify/functions/ms-status.mjs` continue returning this non-terminal state [UNVERIFIED].
3. The buyer interface continues polling without receiving a terminal failure message [UNVERIFIED].
4. No automated notification or recovery workflow runs [UNVERIFIED].

---

### Engineering Checks

1. **Input validation:** `00-hq/site/netlify/functions/ms-status.mjs` includes an explicit URI length check returning HTTP 414.
2. **Secrets:** No API keys or tokens are hardcoded in the reviewed entry points.
3. **Timeouts:** A lease expiration or heartbeat timeout mechanism is not verified in visible worker files [UNVERIFIED].
4. **Unhandled errors:** Crash handling and state transition to terminal error states inside `08-microapps/map-story/service/worker.py` are unverified [UNVERIFIED].

---

### What Could Not Be Run

1. `08-microapps/map-story/service/worker.py` execution pipeline (full script body is not present in workspace context).
2. End-to-end integration tests across `ms-claim.mjs`, `ms-status.mjs`, and worker execution.
