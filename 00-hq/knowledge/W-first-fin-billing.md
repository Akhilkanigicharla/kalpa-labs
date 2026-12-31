# W-first-fin-billing · Billing and refunds (Finance): What must match when the first real sale arrives

_Agent: Kavi · model openai/gpt-oss-20b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T13:21:22Z · status: waits for the free editor (closer.py)_

**Five records that belong to the same Map Story sale (₹299, 25 Dec 2026)**  

| # | Record type | File that writes it | Key fields (example) | How to spot a mismatch |
|---|-------------|---------------------|----------------------|------------------------|
| 1 | **Razorpay payment** | `netlify/functions/app-sales` (writes a blob `app-sales/sale:<pay_id>.json`) | `pay_id: "pay_ABC123"`, `amount: 29900` (paise), `currency: "INR"`, `status: "paid"`, `created_at: "2026-12-25T10:12:00Z"` | Verify that `amount` (29900 paise) equals the product price (₹299) and that `status` is *paid*. If the amount differs, the payment was mis‑recorded. |
| 2 | **Order‑page snapshot** | `netlify/functions/order_page` (writes a blob `order_page/<order_id>.json`) | `order_id: "ord_123"`, `pay_id: "pay_ABC123"`, `product: "map-story"`, `quantity: 1`, `total: 29900`, `currency: "INR"` | Check that the `pay_id` matches the Razorpay payment ID and that `total` equals the payment amount. A different `product` or `quantity` signals a mismatch. |
| 3 | **Sale log (ledger)** | `00‑hq/tools/sales_ledger.mjs` (reads the Netlify blobs and emits a JSON object) | `{ at: "2026-12-25T10:12:00Z", world: "b8", item: "map-story", provider: "razorpay", amount: 299, currency: "INR", state: "paid" }` | The `amount` in the ledger must match the `total` from the order page and the `amount` from the Razorpay record. A different `state` (e.g., *refunded*) would flag a problem. |
| 4 | **Confirmation e‑mail** | `netlify/functions/send_email` (writes a blob `email/<email_id>.json`) | `{ email_id: "eml_456", to: "customer@example.com", subject: "Your Map Story purchase", body: "... amount: ₹299 ...", pay_id: "pay_ABC123" }` | The `pay_id` in the e‑mail must equal the Razorpay payment ID. If the `amount` in the body differs from ₹299, the customer was mis‑informed. |
| 5 | **Money ledger** | `ceo_autopilot.py` (updates `00‑hq/status/money.json`) | `{ "2026-12-25": { "b8": { "map-story": 299 } } }` | The `money.json` entry for the day must contain the same `amount` (299) under the correct product key. If the ledger shows a different value, the accounting entry is wrong. |

**Spotting a mismatch**

1. **Cross‑check `pay_id`** – it must appear in the Razorpay record, the order page snapshot, the e‑mail, and the money ledger. Any missing or altered ID flags a data gap.  
2. **Compare `amount`** – the Razorpay amount (in paise) should equal the order page `total` (converted to paise) and the ledger `amount`. A discrepancy indicates a pricing or conversion error.  
3. **Validate `currency`** – all records should show `INR`. A different currency in any record suggests a copy‑paste mistake.  
4. **Check timestamps** – `created_at` / `at` fields should be within a few seconds of each other. Large gaps may mean the sale was processed twice or the logs are stale.  
5. **Confirm `state`** – the ledger and money ledger should show `paid`. If any record shows `refunded` or `failed`, the sale is incomplete or reversed.

By running the five files in the order above and applying the checks, you can guarantee that the first real Map Story sale is recorded consistently across Razorpay, the order page, the sales ledger, the confirmation e‑mail, and the money ledger.
