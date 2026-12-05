# A249 stress test: harami-piercing (06 Dec 2026)

Paper only. Not advice. Video 12 PEVbcfejet4 (Critical Trading playlist). 
Data: Yahoo Finance daily bars (NIFTYBEES.NS, BANKBEES.NS, JUNIORBEES.NS, GOLDBEES.NS), 01 Feb 2010 to 04 Dec 2026. Indian delivery costs on every buy and sell; flat days earn 0.

## Funnel (train period)
- Variants (settings x 4 ETFs): **8** → 10+ trades: **8** → profitable after costs: **1** → Sharpe > 0.5: **0**
- Train ends 19 Nov 2024; hold-out starts 21 Nov 2024 (looked at once).

## Best variant
- JUNIORBEES|kind=piercing: 31 trades, in the market 3% of days, train Sharpe 0.27, train return +11%, hold-out return +0.3% (buy-and-hold same ETF: +11.3%).
- Better than **84%** of random entries (same count, same holding time).
- Survivors still profitable in the hold-out: **0 of 0**.
- PBO: **0.82**; Deflated Sharpe of best: **0.33**.

## Verdict
**FAIL**: train Sharpe not above 0.5; not better than 95% of random; PBO 0.5 or more (likely overfit); Deflated Sharpe not above 0.95. Not traded, not even on paper.

Gates (A168): train Sharpe > 0.5, profit in the hold-out, better than 95% of random, PBO < 0.5, DSR > 0.95.
