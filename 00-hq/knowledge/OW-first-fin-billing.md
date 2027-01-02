# OW-first-fin-billing · Billing and refunds (Finance): What must match when the first real sale arrives

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-02T02:53:16Z · status: waits for the free editor (closer.py)_

Here are the five records for a Map Story sale and how to spot mismatches:

1. Razorpay: Razorpay system; amount or currency differs from the sale log.
2. Order page: Checkout functions; state differs from the payment provider.
3. Sale log: `00-hq/tools/sales_ledger.mjs`; item name differs from the order.
4. Email: Razorpay system; payment ID differs from the sale log.
5. money.json: `ceo_autopilot.py`; total sum differs from the sale log.
