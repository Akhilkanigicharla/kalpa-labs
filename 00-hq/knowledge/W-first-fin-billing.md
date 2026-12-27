# W-first-fin-billing · Billing and refunds (Finance): What must match when the first real sale arrives

_Agent: Kavi · model openai/gpt-oss-20b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T12:21:23Z · status: waits for the free editor (closer.py)_

**First Map Story sale (25 Dec 2026) – five linked records**

| # | Record type | File that writes it | How to spot a mismatch |
|---|-------------|---------------------|------------------------|
| 1 | **Razorpay payment** | `site/netlify/functions/app_sales.js` (writes the Netlify blob `app-sales/<sale‑id>.json`) | In the blob, `provider` must be `"razorpay"`, `amount` = 299, `currency` = `"INR"`, `state` = `"paid"`. Any other value flags a payment‑record error. |
| 2 | **Order‑page entry** | same `app_sales.js` blob (`app-sales/<sale‑id>.json`) | The blob must contain `item` = `"map-story"`, `amount` = 299, `currency` = `"INR"`, and a timestamp of 2026‑12‑25 T… . A mismatch here means the checkout did not capture the order correctly. |
| 3 | **Sale log** | `00‑hq/tools/sales_ledger.mjs` (read‑only) | The log entry for this sale is read from the `app-sales` blob. Verify that the log shows the same `sale‑id`, `item` = `"map-story"`, `amount` = 299, `currency` = `"INR"`, `provider` = `"razorpay"`, `state` = `"paid"`, and the same timestamp. Any divergence indicates a logging error. |
| 4 | **Email** | `site/netlify/functions/email.js` (writes the Netlify blob `emails/<email‑id>.json`) | The email blob must have a subject containing “Map Story skill”, a body that lists ₹299 INR, and a timestamp matching the sale time. A different amount or product name signals a communication mismatch. |
| 5 | **money.json** | `00‑hq/status/money.json` (updated daily by `ceo_autopilot.py`) | The JSON should contain an entry for `2026‑12‑25` with `map‑story: 299` (INR). The day‑total must equal the sum of all individual sales; a different value indicates an accounting slip. |

**Spotting a mismatch**

1. **Order‑ID consistency** – the same ID must appear in all five records.  
2. **Amount** – every record must show ₹299 for the Map Story skill.  
3. **Currency** – all must be INR.  
4. **Timestamp** – all must be 2026‑12‑25 (or the exact ISO string for that day).  
5. **Product identifier** – only `map-story` should be present.  

If any field diverges, that record is inconsistent and requires investigation.
