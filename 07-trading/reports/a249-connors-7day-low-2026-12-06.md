# A249 stress test: connors-7day-low (06 Dec 2026)

Paper only. Not advice. Video 01 _9Bmxylp63Y (Critical Trading playlist). 
Data: Yahoo Finance daily bars (NIFTYBEES.NS, BANKBEES.NS, JUNIORBEES.NS, GOLDBEES.NS), 01 Feb 2010 to 04 Dec 2026. Indian delivery costs on every buy and sell; flat days earn 0.

## Funnel (train period)
- Variants (settings x 4 ETFs): **24** → 10+ trades: **24** → profitable after costs: **8** → Sharpe > 0.5: **0**
- Train ends 19 Nov 2024; hold-out starts 21 Nov 2024 (looked at once).

## Best variant
- GOLDBEES|n=7,atr_k=2: 114 trades, in the market 26% of days, train Sharpe 0.18, train return +15%, hold-out return -0.9% (buy-and-hold same ETF: +58.8%).
- Better than **58%** of random entries (same count, same holding time).
- Survivors still profitable in the hold-out: **0 of 0**.
- PBO: **0.75**; Deflated Sharpe of best: **0.10**.

## Verdict
**FAIL**: train Sharpe not above 0.5; lost money in the hold-out; not better than 95% of random; PBO 0.5 or more (likely overfit); Deflated Sharpe not above 0.95. Not traded, not even on paper.

Gates (A168): train Sharpe > 0.5, profit in the hold-out, better than 95% of random, PBO < 0.5, DSR > 0.95.
