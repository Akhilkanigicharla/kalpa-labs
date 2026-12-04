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

## 0b. Holdout rule, written after the engine check (section 2) and before running it
The clock-order engine check left two sleeves with a positive result: fresh_v long on 12h and on 1d.
Holdout data they have never seen: the 21-year H1 file (ZombitX64, server time) from 2004-06 to 2009-02,
before the M1 data starts. Clock-order simulator, fixed $0.40/oz, 10 clock-order placebo runs.
PASS for a sleeve: at least 60 trades, average R ≥ +0.05 after cost, and above the mean of the placebo runs.
A pass makes the sleeve a candidate for a demo test only.

## 1. Results with the repo's simulator (`reports/timeframe-ladder-2026-12-04.json`)
Port check: 1h 2019–2020, long 840/840 and short 775/775 trades identical to `best_combo_gold.msnr_trades`.
- T: 15m and 30m lose or sit below placebo; 6h–1d longs average +0.26 to +0.42R but only 12h long beat all 10
  placebo runs. 12h long passed T and C (bot 3,122R → 3,250R, Sharpe 3.23 → 3.28).
- E: target 3R (2,219R → 2,689R) and half-at-2R (→ 2,370R) passed; target 1.5R failed.
**These verdicts are void.** Reading them showed placebo trades (random zones) earning +0.1 to +0.4R per trade
after cost, on both the buy and the sell side, at every timeframe. Random entries cannot do that, so the
simulator itself was checked.

## 2. Engine check (unplanned; `research/engine_check.py`, `reports/engine-check-2026-12-04.json`)
`src/smc.simulate` (used by every MSNR fresh_v and qm backtest) handles zones in the order they became known.
When two zones are pending, the earlier-known (usually lower) one wins if price reaches it, and the trade at the
other zone, which price touched first and which then lost, is dropped after the fact. A live limit order cannot
do that: the first order touched is filled (`CMixEngine`: "first fill cancels other pendings").

No-edge data (real gold minute moves with random signs, 2014–2021, zero cost, 12 runs):
| Simulator | Avg R per trade | Win % (2R target; fair value 33%) |
|---|---|---|
| Repo order | **+0.232** | 41.5 |
| Clock order (first zone touched wins) | −0.027 | 32.8 |
The same gap shows on a plain Gaussian random walk (`tests/test_engine_clock_order.py`).

Real gold, 2009-03 to 2026-01, fixed $0.40, the four live fresh_v strategies (weights 1, 1, 1, 0.5):
| | Trades | Total R | 2009–17 | 2018–26 | Worst drop | Sharpe |
|---|---|---|---|---|---|---|
| Repo order (what every bot backtest used) | 17,509 | +2,219 | +1,032 | +1,187 | −53 | 2.64 |
| Clock order (how the live EA trades) | 19,558 | **−1,843** | −1,085 | −758 | −1,900 | −2.04 |
Per strategy in clock order: 1h long −0.129R (3/18 years positive), 2h long −0.068R, 2h short −0.104R,
4h long −0.007R; win rates 33–36%. Jul 2024 to Jan 2026 only: repo order +336R, clock order +20R with a
−52R worst drop (15.7% at 0.30% risk; E8's limit is 8%).
Every timeframe in clock order: all sells lose; buys lose on 1h–4h, are flat on 6h and 8h (+0.04R), and are
positive on 12h (+0.131R, 766 trades, 13/18 years, +0.107 / +0.156 by half, +0.10 at 2x cost, placebo mean
+0.015, max +0.067) and 1d (+0.173R, 378 trades, 11/17 years, placebo mean +0.098, max +0.162).

## 3. Holdout 2004-06 to 2009-02 (rule in section 0b)
| Sleeve | Trades | Win % | Avg R after cost | Placebo mean / max | Pass |
|---|---|---|---|---|---|
| 12h long | 186 | 45.7 | +0.301 | −0.025 / +0.037 | yes |
| 1d long | 101 | 43.6 | +0.261 | +0.167 / +0.477 | yes by the rule, weak (inside the placebo range) |

## 4. Verdict
1. The bot's backtest profit (final-E8 +$8,696, 21-year +0.187R, every "bot" baseline in A360–A368) came from
   the simulator's ordering error. In clock order the live fresh_v mix loses. The demo's losses are expected.
2. Not tested here: qm (same simulator, same error expected), EMA9 and EA+MSNR (different simulators).
3. One candidate survives: fresh_v long on 12h (1d weaker). It is small: about +100R in 17 years, roughly
   +$3,000 on $10K at 0.30% risk, worst drop −28R. It does not meet the E8 target on its own.
4. Do not buy the E8 account. Next: retest all 13 strategies in clock order and rebuild the EA from what passes.
Trials count: 111. The earlier outside-strategy results (scalps, quant sleeves) used their own minute-level
simulators and stand; their comparisons "against the bot" do not.
