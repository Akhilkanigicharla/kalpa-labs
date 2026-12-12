# Quick wins study (A490), 11 Dec 2026

Asked by Akhil 12 Dec 02:19 IST after the bot's two quick EMT wins on 11 Dec. Research only, demo only, nothing on the server changed.

**Data:** OANDA XAU_USD 1-minute bars, 2009-01 to 2026-12-11 18:07 UTC (Hugging Face `bunqi/OANDA_XAUUSD_Gold`). Run by `.github/workflows/quick-wins-replay.yml`; script `research/quick_wins.py`. Cost 0.20 per oz. News gate: US jobs report days only (full event file not in repo), same for every variant.

**Setups (same entries, different management):** EMT M5 and Order block H1 (both in v1.4), Valid FVG H1 and VWAP fail M5 (not in v1.4).

**Management tried:** current exits; moving stop (lock at +0.5R, trail 0.5R; or lock at +0.3R, trail 0.35R); take profit at 1R; half off at +0.5R; 3-leg grid (a third each, adds at -0.3R and -0.6R, one shared stop, worst case 0.7R of one normal trade, no adds once the trade is up 0.5R); walk-forward ML confidence (logistic model, each year trained only on earlier trades, keeps the top half).

## Since 2020, all four setups, $10K at 0.30% risk

| Management | Trades | Win | Avg win | Avg loss | Per trade | $ | Max drawdown |
|---|---|---|---|---|---|---|---|
| Current exits | 2,993 | 57% | +0.62R | -0.99R | -0.074R | -6,247 | 6,376 |
| Moving stop 0.3R | 2,993 | 72% | +0.27R | -0.93R | -0.065R | -5,532 | 5,588 |
| Grid, 3 legs | 2,993 | 68% | +0.27R | -0.69R | -0.035R | -2,816 | 2,927 |
| ML confidence, current exits | 1,447 | 78% | +0.33R | -1.00R | +0.038R | +1,482 | 576 |
| ML confidence + grid | 1,447 | 81% | +0.19R | -0.69R | +0.022R | +696 | 205 |

Moving stops and take-profit at 1R raise the win rate but shrink the average win by about as much; none turns a losing setup into a winning one. The grid used all 3 legs in 42% of trades. The confidence filter's gain is mostly 2026 ($1,396 of $1,482).

## The one setup that held up: VWAP fail M5 with the confidence filter

Per trade, filtered (unfiltered in brackets): 2020 +0.07R (-0.16), 2021 +0.30 (+0.06), 2022 +0.10 (0.00), 2023 +0.27 (-0.23), 2024 +0.15 (+0.01), 2025 +0.15 (-0.20), 2026 +0.32 (-0.07). 326 trades since 2020, win 76%, +$2,019, max drawdown $257.

EMT M5 since 2020: win 74%, avg win +0.25R, avg loss -1.0R, -0.076R per trade; filtered -0.015R. Many small wins, a rare full loss takes several back.

## 11 Dec on these prices

- EMT sell at 19:10 IST: reproduced, +0.12R, closed within the minute (bot: +0.11R in 14 s). ML confidence high.
- EMT sell at 15:00 IST (bot +0.55R): not produced on OANDA prices.
- VWAP fail took 3 buys 06:40-07:10 IST: +0.13R, -1R, -1R. The confidence filter marked all three low and would have skipped them.
