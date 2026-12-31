# R-b6-chart-check-20261227 · Chart check: Ledger Peaks dashboard

_Agent: Chitragupta · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-26T19:24:28Z · status: waits for the free editor (closer.py)_

Charts:
1. AI bill KPI: Number card; value from `total_month`; no visual length.
2. Losing money KPI: Number card; value is count of customers with `margin_pct < 0`; no visual length.
3. Savings found KPI: Number card; value from `savings_month`; no visual length.
4. Cost per day: Line/Bar chart (via `LP.dayChart`); x-axis is dates from `by_day`, y-axis is cost.
5. By feature: Bar list (via `LP.rows`); length set by `by_feature` values.
6. By model: Bar list (via `LP.rows`); length set by `by_model` values.
7. Margin per customer: Horizontal bars; length set by `used` (AI cost as % of revenue).
8. DPDP readiness: Number card; value from `dpdp.score` out of `dpdp.of`.

Faults:
- 06-finops/design/dashboard.html line 104 · AI bill value has no currency unit (₹) · Add ₹ before `data-lp="total_month"`.
- 06-finops/design/dashboard.html line 108 · Savings value has no currency unit (₹) · Add ₹ before `data-lp="savings_month"`.
- 06-finops/design/dashboard.html line 111 · Day chart has no text alternative for screen readers · Add `aria-label="Daily AI cost chart"` to the div.
- 06-finops/design/dashboard.html line 156 · Bar width represents cost (`used`), but is placed next to margin %; a wider bar indicates a worse margin, which is counter-intuitive · Change `width:${used}%` to `width:${100 - used}%` to represent margin, or label the bar "AI Cost %".
- 06-finops/design/dashboard.html line 144 · KPI numbers (`k-loss`, `total_month`) jump instantly to value · Implement a CSS transition or JS counter for easing.

Best first fix:
Line 156: Change the bar logic so the width represents the margin (revenue minus cost) rather than the cost, ensuring that a longer bar equals a "better" result.

Verdict: FIX 5

Sources: `06-finops/design/dashboard.html`
