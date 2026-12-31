# OW-first-fin-billing · Billing and refunds (Finance): What must match when the first real sale arrives

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-30T00:25:33Z · status: waits for the free editor (closer.py)_

**Billing‑and‑refunds check‑list – first real Map Story sale (25 Dec, company‑room)**  
*Checked by:* **fin‑auditor** *Target:* **money** *Product:* **Map Story**

| # | Record that must exist for the sale | Repo file that creates / updates it* | How a mismatch is spotted |
|---|--------------------------------------|--------------------------------------|----------------------------|
| 1 | **Razorpay webhook payload** – the raw payment notification (order‑id, amount, currency, status) | *UNVERIFIED* – the Razorpay‑handler script is not present in the supplied repo | Compare the `order_id` and `amount` with the Order‑Page entry; any difference flags a mismatch |
| 2 | **Order‑page entry** – the web‑form submission that the buyer completes (product code, price, buyer email) | *UNVERIFIED* – the order‑page controller is not listed in the repo | Verify that the `product_code` matches “Map Story” and that the `price` equals the amount recorded in the Razorpay payload |
| 3 | **Sale‑log record** – a line appended to the sales ledger (sale‑id, product, amount, timestamp) | **00‑hq/tools/sales_ledger.mjs** | Look for the new line with the same `sale_id` as the Razorpay payload; mismatched `amount` or missing line = error |
| 4 | **Confirmation email** – the receipt sent to the buyer (subject, amount, product name, payment reference) | *UNVERIFIED* – email‑dispatch code is not part of the provided files | Scan the email body for the `payment_reference` and `amount`; they must echo the Razorpay and Order‑Page values |
| 5 | **money.json** – the aggregated revenue snapshot (total‑sales‑value, last‑updated‑timestamp) | **00‑hq/status/money.json** (updated by the revenue‑reconciliation job described in **00‑hq/revenue/README.md**) | After the sale, the `total_sales_value` should increase by the exact `amount` from the Razorpay payload; any deviation signals a mismatch |

\*If a file is not present in the repository, the source is marked **UNVERIFIED** rather than invented.  

**Spot‑the‑gap routine (fin‑auditor)**  
1. Pull the latest Razorpay webhook JSON.  
2. Pull the latest Order‑page record (DB or log).  
3. Open `sales_ledger.mjs` output (usually `sales.log` or similar).  
4. Retrieve the buyer’s confirmation email (mailbox or log).  
5. Load `00‑hq/status/money.json`.  

If any of the five fields—*order_id / sale_id*, *product code*, *amount*, *timestamp*—do not line up across all five sources, the sale is flagged for review.  

---  

*All facts are taken from the listed repository files; anything not found is marked UNVERIFIED.*
