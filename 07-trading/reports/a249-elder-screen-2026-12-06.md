# A249 stress test: elder-screen (06 Dec 2026)

Paper only. Not advice. Video 09 tbronjDYeUs (Critical Trading playlist). 
Data: Yahoo Finance daily bars (NIFTYBEES.NS, BANKBEES.NS, JUNIORBEES.NS, GOLDBEES.NS), 01 Feb 2010 to 04 Dec 2026. Indian delivery costs on every buy and sell; flat days earn 0.

## Funnel (train period)
- Variants (settings x 4 ETFs): **16** → 10+ trades: **15** → profitable after costs: **15** → Sharpe > 0.5: **11**
- Train ends 19 Nov 2024; hold-out starts 21 Nov 2024 (looked at once).

## Best variant
- GOLDBEES|tp=0.3,trail=0.1: 12 trades, in the market 84% of days, train Sharpe 0.82, train return +280%, hold-out return +56.0% (buy-and-hold same ETF: +58.8%).
- Better than **94%** of random entries (same count, same holding time).
- Survivors still profitable in the hold-out: **11 of 11**.
- PBO: **0.73**; Deflated Sharpe of best: **0.91**.

## Verdict
**FAIL**: not better than 95% of random; PBO 0.5 or more (likely overfit); Deflated Sharpe not above 0.95. Not traded, not even on paper.

Gates (A168): train Sharpe > 0.5, profit in the hold-out, better than 95% of random, PBO < 0.5, DSR > 0.95.
