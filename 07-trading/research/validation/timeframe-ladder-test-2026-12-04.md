# A369: the bot's own winning engine (MSNR fresh_v) on every timeframe, plus exit tests (4 Dec 2026)

Akhil (4 Dec 2026): "make bot better in all time frames, use best of what you got, not the same results".
A360–A368 added outside ideas (96 trials, none passed). This test stays inside the bot: fresh_v makes about 95%
of the backtest profit and runs only on 1h, 2h and 4h. Here it runs on 15m to daily, and its exits are retested.

## 0. Pass rules (written and committed before any result)
Data: HistData M1 2009-03 to 2026-01 (HF `vichetkao/xauusd_dataset_2026`), converted to broker server time
(New York + 7 h) and resampled to each timeframe (same bar boundaries as MT5).
Engine: the repo's fresh_v research engine exactly (key level k=2, storyline off, EMA9 rising filter, entry at
the level, stop = level − 1 ATR14, target 2R, one trade at a time per strategy, shorts on mirrored price),
ported to numba for speed. The port must reproduce `best_combo_gold.msnr_trades` trade for trade on 1h bars
(long and short) before any result is read.
Cost: a fixed $0.40/oz round trip on every trade in every year (stricter than the harness's percent-of-price
cost); stress $0.80. Halves: 2009–2017 and 2018–2026.
Bars to wait for a fill / hold: 15m and 30m (20, 48) as the 1h; 1h (20, 48), 2h (10, 24), 4h (10, 20) as live;
6h, 8h, 12h, 1d (10, 20) as the 4h.

### T. Timeframe ladder (12 new trials)
Reference only (already live): 1h long, 2h long, 2h short, 4h long.
New: long and short on 15m, 30m, 6h, 8h, 12h, 1d.
PASS for a sleeve: at least 300 trades (150 for 12h and 1d); average R ≥ +0.05 after cost in BOTH halves;
average R > 0 at $0.80; and average R above every one of 10 placebo runs (same zones moved to random bars).

### C. Does it make the bot better? (only for sleeves that pass T)
Bot = the 21-year harness trades inside the window. All passing sleeves are added together at weight 0.5 each.
PASS: total R higher than the bot in both halves; total R ÷ worst drawdown higher than the bot's; daily Sharpe
not lower than the bot's in either half; deflated Sharpe probability of the added sleeves ≥ 0.95 at 111 trials.

### E. Exits on the four live fresh_v strategies (3 trials; weights 1, 1, 1, 0.5)
- E1 target 1.5R. E2 target 3R. E3 half off at 2R, stop to entry, the rest to 4R (time stop unchanged).
PASS: weighted total R higher than the 2R baseline in both halves, also at $0.80, worst drawdown no more than
10% worse.

Trials count: 96 + 15 = 111. Anything that passes still goes to the demo first (handoff rule 8).
