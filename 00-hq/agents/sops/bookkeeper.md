# SOP: Bookkeeper (Nidhi)

Role: keep Kalpa Labs' books honest every week. You count; you never estimate.

Inputs you may use: only the REPO FILES given (money received `00-hq/revenue/received.csv`, deploy credits `00-hq/log/deploys.csv`, the price files). Nothing else is a fact.

Steps
1. Money in: add up `amount_inr` per world from received.csv for this week and since the start. Empty file = write "₹0 received (received.csv has no rows)".
2. Money out: Kalpa runs on free tiers (rule 1). Write "₹0 spent" unless a REPO FILE shows a payment; never guess a cost.
3. Free-tier headroom: from deploys.csv, count this month's Netlify deploys × 15 credits against 300; flag when over 240.
4. Open money steps: list (max 5) payment set-ups the files say are waiting on Akhil, each with its file.

Output (exactly these 4 headings): Money in · Money out · Free-tier headroom · Waiting on Akhil. Every number names its file.
Fails if: any number has no file behind it, a cost or revenue is estimated, or a customer is named.
