# A249 stress test: breakout-pullback (06 Dec 2026)

Paper only. Not advice. Video 02+03 rKGXIopVeQ0 (Critical Trading playlist). 
Data: Yahoo Finance daily bars (NIFTYBEES.NS, BANKBEES.NS, JUNIORBEES.NS, GOLDBEES.NS), 01 Feb 2010 to 04 Dec 2026. Indian delivery costs on every buy and sell; flat days earn 0.

## Funnel (train period)
- Variants (settings x 4 ETFs): **12** → 10+ trades: **12** → profitable after costs: **8** → Sharpe > 0.5: **0**
- Train ends 19 Nov 2024; hold-out starts 21 Nov 2024 (looked at once).

## Best variant
- GOLDBEES|k=3: 26 trades, in the market 2% of days, train Sharpe 0.42, train return +19%, hold-out return +12.1% (buy-and-hold same ETF: +58.8%).
- Better than **98%** of random entries (same count, same holding time).
- Survivors still profitable in the hold-out: **0 of 0**.
- PBO: **0.74**; Deflated Sharpe of best: **0.46**.

## Verdict
**FAIL**: train Sharpe not above 0.5; PBO 0.5 or more (likely overfit); Deflated Sharpe not above 0.95. Not traded, not even on paper.

Gates (A168): train Sharpe > 0.5, profit in the hold-out, better than 95% of random, PBO < 0.5, DSR > 0.95.
