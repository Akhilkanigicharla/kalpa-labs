# A249 stress test: bollinger-trend (06 Dec 2026)

Paper only. Not advice. Video 08 FdU3q1wspbk (Critical Trading playlist). 
Data: Yahoo Finance daily bars (NIFTYBEES.NS, BANKBEES.NS, JUNIORBEES.NS, GOLDBEES.NS), 01 Feb 2010 to 04 Dec 2026. Indian delivery costs on every buy and sell; flat days earn 0.

## Funnel (train period)
- Variants (settings x 4 ETFs): **8** → 10+ trades: **4** → profitable after costs: **4** → Sharpe > 0.5: **2**
- Train ends 19 Nov 2024; hold-out starts 21 Nov 2024 (looked at once).

## Best variant
- NIFTYBEES|sd_in=2: 11 trades, in the market 43% of days, train Sharpe 0.78, train return +135%, hold-out return +4.0% (buy-and-hold same ETF: +12.5%).
- Better than **94%** of random entries (same count, same holding time).
- Survivors still profitable in the hold-out: **1 of 2**.
- PBO: **0.53**; Deflated Sharpe of best: **0.93**.

## Verdict
**FAIL**: not better than 95% of random; PBO 0.5 or more (likely overfit); Deflated Sharpe not above 0.95. Not traded, not even on paper.

Gates (A168): train Sharpe > 0.5, profit in the hold-out, better than 95% of random, PBO < 0.5, DSR > 0.95.
