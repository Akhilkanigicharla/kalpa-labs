# A387: a bot that wins more than 50% of its trades on every timeframe, lower ones included (5 Dec 2026)

Akhil (5 Dec 2026): "I want the latest bot that beats 50% in real time, which includes all the trades in all the
time frames including lower."
Reading taken: 50% = win rate. Measure, with the simulator that reproduced his live trades (A384), what the
bot's entry does on every timeframe when the target is set so that more than half the trades win, and what
that earns. A380 did this with the older simulator, which over-counted trades; this is the corrected version.

## 0. Runs and pass rule (written and committed before any result)
Simulator `research/live_gates.py`: 1-minute bars 2009-03 to 2026-12-04, live gate rules, ISM/ADP news by rule,
rejected limits, the demo's cost ($0.20 spread, no commission). A win = a trade that ends above zero.
Streams: fresh_v long and short on 5min, 15min, 30min, 1h, 2h, 4h, 12h (wait 20 / hold 48 bars on 5–30min as
before) = 14, each at targets 2R, 1R, 0.75R, 0.5R = 56 runs. 26 of them are new settings
(count 292 + 26 = 318 would undercount: all 56 are new in this simulator, so count 292 + 56 = 348).
Reported per run: trades, win rate, average R, both halves (to 2017 / from 2018), 2026.
Reported per target for "all timeframes together" (the bot Akhil describes): trades a week, win rate, total R.
PASS for a run or for a combined bot: win rate above 50%, and average R above zero in both halves, and average R
above zero at the stress cost ($0.40 spread + $0.20 a trade).
If a combined bot passes, it is built into the EA as a demo setting. If not, the table is the answer and any
build of a failing setting needs Akhil's explicit yes after he has seen what it earns. Demo only. Research only.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `406d64d`)

**Short answer: a bot that takes every setup on every timeframe fails at every target: it can win 54% of its trades and still lose 0.19R on each. Two single settings pass, both on the 12-hour chart: buys with a 1R target (54.1% wins, +0.083R) and with a 0.75R target (59.4% wins, +0.040R). Trials count is now 348.**

### 1a. All timeframes together (fresh_v buys and sells, 5min to 12h)

| Target | Trades a week | Win % | Avg R | To 2017 | From 2018 | At stress cost | 2026 total R | Verdict |
|---|---|---|---|---|---|---|---|---|
| 2.0R | 243 | 27.8% | -0.186 | -0.208 | -0.164 | -0.551 | -475.4 | fail |
| 1.0R | 305 | 40.6% | -0.188 | -0.215 | -0.162 | -0.534 | -706.6 | fail |
| 0.75R | 329 | 46.3% | -0.189 | -0.218 | -0.161 | -0.528 | -745.5 | fail |
| 0.5R | 358 | 53.8% | -0.190 | -0.220 | -0.163 | -0.519 | -1025.5 | fail |

### 1b. By timeframe, buys: win % and average R at each target

| Timeframe | 2R | 1R | 0.75R | 0.5R | Trades at 2R |
|---|---|---|---|---|---|
| 5min | 25% / -0.254 | 38% / -0.250 | 43% / -0.248 | 50% / -0.251 | 58,206 |
| 15min | 30% / -0.136 | 43% / -0.137 | 49% / -0.143 | 57% / -0.140 | 21,111 |
| 30min | 31% / -0.094 | 45% / -0.094 | 52% / -0.092 | 61% / -0.084 | 11,360 |
| 1h | 33% / -0.028 | 47% / -0.053 | 53% / -0.064 | 63% / -0.052 | 6,394 |
| 2h | 35% / -0.005 | 48% / -0.038 | 54% / -0.048 | 64% / -0.042 | 3,718 |
| 4h | 36% / +0.016 | 48% / -0.036 | 56% / -0.023 | 66% / -0.012 | 2,041 |
| 12h | 40% / +0.164 | 54% / +0.083 | 59% / +0.040 | 68% / +0.017 | 594 |

### 1b. By timeframe, sells: win % and average R at each target

| Timeframe | 2R | 1R | 0.75R | 0.5R | Trades at 2R |
|---|---|---|---|---|---|
| 5min | 25% / -0.257 | 37% / -0.262 | 42% / -0.266 | 48% / -0.272 | 72,117 |
| 15min | 30% / -0.119 | 43% / -0.132 | 49% / -0.136 | 57% / -0.140 | 23,760 |
| 30min | 31% / -0.087 | 45% / -0.096 | 52% / -0.091 | 60% / -0.101 | 12,419 |
| 1h | 31% / -0.078 | 47% / -0.061 | 53% / -0.063 | 62% / -0.068 | 6,864 |
| 2h | 34% / -0.031 | 49% / -0.032 | 55% / -0.032 | 64% / -0.037 | 3,832 |
| 4h | 36% / -0.001 | 50% / -0.006 | 57% / -0.008 | 66% / -0.014 | 1,983 |
| 12h | 36% / +0.032 | 51% / +0.011 | 59% / +0.019 | 69% / +0.029 | 647 |

### 1c. The 12-hour buy strategy at each target

| Target | Trades | Win % | Avg R | Total R | To 2017 | From 2018 | At stress cost | 2026 trades | 2026 total R | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 2.0R | 594 | 40.4% | +0.164 | +97.6 | +0.126 | +0.204 | +0.120 | 24 | -4.2 | fail: wins under 50% |
| 1.0R | 764 | 54.1% | +0.083 | +63.2 | +0.018 | +0.150 | +0.051 | 26 | -4.0 | PASS |
| 0.75R | 840 | 59.4% | +0.040 | +33.5 | +0.005 | +0.076 | +0.007 | 29 | -4.5 | PASS |
| 0.5R | 959 | 67.8% | +0.017 | +16.8 | -0.010 | +0.045 | -0.016 | 34 | -2.5 | fail |

### 1d. What the numbers say
1. **Lower timeframes lose because of the spread alone.** A buy limit fills when the ask reaches it, so the trade starts one spread ($0.20) under water. On a 5-minute setup the stop is a few dollars away, so that is 0.25R gone on every trade; on a 12-hour setup the stop is about $40 away and it is nothing. No target fixes this.
2. **A win rate above 50% with profit exists on the 12-hour buys only.** 1R target: 54.1% wins, +0.083R a trade, +63.2R over 764 trades. That is less total profit than the 2R version (+97.6R over 594 trades), and its first half is thin (+0.018R).
3. **This differs from A379/A380**, where the 1R version made nothing. Two things changed: the simulator now follows the live rules, and the cost is the demo's measured one, not the $0.40 assumed before. At the stress cost the 1R version still makes +0.051R.
4. **2026 is a losing year for every 12-hour version** (about −4R).

### 1e. What was built
The rule in section 0 covered a build only for a passing all-timeframes bot. A single passing setting is offered instead as an optional demo preset, because it needs one input and changes no default:
- `CMixEngine.mqh`: new input `inp_MixTargetR` (default 2.0, limits 0.25–5.0) used for the limit-order target. Not compiled here (no MetaEditor in the cloud); the server's setup script compiles it and stops safely on an error.
- `presets/Demo_Rebuild_10K_win54.set`: identical to `Demo_Rebuild_10K.set` plus `inp_MixTargetR=1.0`.
- Test: `tests/test_ea_the5ers_rules.py::test_a387_target_is_an_input_and_the_win54_preset_only_changes_the_target`.

Run again: `cd 07-trading && python3 research/winrate50.py /tmp/gold_m1_stitched.parquet` (about 5 minutes). Numbers: `reports/winrate-50-live-rules-2026-12-05.json`. Demo only. Research only, not investment advice.


## Correction, 5 Dec 2026 (A388)
The MetaQuotes-Demo export used for 2026 is stamped server time minus 2 hours, not UTC, so March–October 2026 bars were one hour off in this run. Re-run on the corrected clock: no verdict changed; 2026 figures moved (12-hour buys at 2R −7.4R instead of −4.2R; rebuilt-EA order handling −15.9R instead of −10.8R; old live mix −57.6R instead of −51.2R); the 9-of-9 live match (winter week) is unchanged. Details: `broker-data-backtest-2026-12-05.md` section 1a.
