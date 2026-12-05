# A395: scalping (5-minute and 15-minute) added to the quant brain inside MT5

Akhil, 5 Dec 2026: "I ask brain to take scalping as well why you skipped it". A394 put the brain on the EA's 11 strategies (1h to 12h) and left 5-minute trading out because the EA had no code for it. This item adds it.

## 0. Design and rules, written before any result (trial 352)

**What is added to the EA**
- 8 new strategies: the same two setups the EA already trades (fresh_v and qm), long and short, on M5 and M15. EA indices 13 to 20.
- Order life is the 1h strategies' own numbers, not tuned: a limit order waits 20 bars and a trade is closed after 48 bars (M5: 100 minutes / 4 hours; M15: 5 hours / 12 hours).
- Everything else is the EA's existing code path: gates (rollover, news, spike, weekend), minimum stop of $1.50 or 3 x spread, sizing, daily stop.

**Brain**
- Same 15 inputs, same model settings (60 trees, 15 leaves), same rule (trade a setup when its score is in the top 30% of training scores), same 1R target as A394. Retrained on all 19 strategies. Nothing else is changed or tried.
- Setups whose stop is nearer than $1.50 are never traded by the EA, so they are left out of training and of every run below.

**Backtest (live-matched simulator, A384)**
- 1-minute data in server time, 2013 to 4 Dec 2026 (walk-forward: each year is scored by a brain trained only on setups that ended before that year). Spread $0.20, zero commission, 0.01 lot.
- Three runs, as in A394: no brain, brain, brain trained on shuffled labels. Each is reported for all 19 strategies and split into scalping (M5 + M15) and slow (1h to 12h).

**What counts as skill (decided now)**
- The brain's average R is above zero in both halves (to June 2019, from July 2019), and at least 0.02R above the shuffled-label brain's.
- Anything else is reported as "no measured skill". The demo preset is built either way, because Akhil asked to see it run live, with the result written in its header.

**Known limits, stated before the run**
- Inside one minute the simulator cannot see whether stop or target came first; when both are inside the same minute it counts the stop. Scalping stops are small, so this makes the scalping result somewhat too pessimistic.
- Real spread on M5 moves around; $0.20 is the measured average on the demo. A $2 stop pays 0.1R in spread.
- At 0.01 lot a scalp risks about $1.50 to $5, a 12h trade about $74, so dollar totals are dominated by the slow trades. R is the fair comparison.
- Not compiled here (no MetaEditor). Demo only. Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `4b2b1e4`)

**Short answer: scalping is now in the EA and in the brain. In the backtest it loses: the brain's scalps win 46.5% at a 1R target and lose 0.072R a trade. By the rule in section 0 the brain has no measured skill (-0.066R against -0.080R for the shuffled-label brain: a 0.014R gap, under the 0.02R bar, and below zero in both halves).**

### 1a. All 19 strategies, 2013–4 Dec 2026, live rules, 1R target, 0.01 lot

| Run | Trades | A week | Win % | Avg R | To Jun 2019 | From Jul 2019 | Dollars | Last two years: trades / win % / $ | 2026: trades / win % / $ |
|---|---|---|---|---|---|---|---|---|---|
| No brain | 101,517 | 139.7 | 46.3% | -0.075 | -0.070 | -0.076 | -24,149 | 30,821 / 46.5% / -11,916 | 15,237 / 47.4% / -6,793 |
| Brain (top 30%) | 46,327 | 63.8 | 46.8% | -0.066 | -0.068 | -0.065 | -10,719 | 13,306 / 46.7% / -5,097 | 5,971 / 47.3% / -3,192 |
| Brain trained on shuffled labels | 48,920 | 67.3 | 46.0% | -0.080 | -0.096 | -0.073 | -12,650 | 12,064 / 47.4% / -5,149 | 6,319 / 48.1% / -3,579 |

### 1b. Scalping only (M5 + M15)

| Run | Trades | A week | Win % | Avg R | To Jun 2019 | From Jul 2019 | Dollars | Last two years: trades / win % / $ | 2026: trades / win % / $ |
|---|---|---|---|---|---|---|---|---|---|
| No brain | 81,317 | 111.9 | 45.8% | -0.083 | -0.079 | -0.084 | -18,487 | 28,043 / 46.3% / -9,240 | 13,952 / 47.5% / -4,470 |
| Brain (top 30%) | 37,623 | 51.8 | 46.5% | -0.072 | -0.076 | -0.071 | -8,115 | 11,986 / 46.5% / -4,197 | 5,282 / 47.4% / -2,330 |
| Brain trained on shuffled labels | 39,425 | 54.3 | 45.6% | -0.088 | -0.108 | -0.082 | -9,454 | 10,771 / 47.3% / -3,304 | 5,611 / 48.0% / -2,402 |

### 1c. Slow only (1h to 12h)

| Run | Trades | A week | Win % | Avg R | To Jun 2019 | From Jul 2019 | Dollars | Last two years: trades / win % / $ | 2026: trades / win % / $ |
|---|---|---|---|---|---|---|---|---|---|
| No brain | 20,200 | 27.8 | 48.0% | -0.040 | -0.054 | -0.029 | -5,662 | 2,778 / 48.2% / -2,676 | 1,285 / 46.4% / -2,324 |
| Brain (top 30%) | 8,704 | 12.0 | 48.3% | -0.038 | -0.053 | -0.024 | -2,605 | 1,320 / 48.7% / -900 | 689 / 46.4% / -861 |
| Brain trained on shuffled labels | 9,495 | 13.1 | 47.8% | -0.044 | -0.073 | -0.019 | -3,196 | 1,293 / 48.3% / -1,846 | 708 / 48.2% / -1,178 |

The slow rows differ a little from A394 (7,318 brain trades there) because this is a different brain: one model trained on all 19 strategies, with a different cut-off.

### 1d. Brain run by strategy (trades, dollars at 0.01 lot)

| Strategy | Trades | Dollars |
|---|---|---|
| fresh_v long 5min | 8,841 | -2,587 |
| fresh_v long 15min | 5,367 | -1,747 |
| fresh_v short 5min | 8,874 | -1,495 |
| qm long 5min | 3,190 | -1,221 |
| fresh_v long 1h | 2,584 | -1,073 |
| fresh_v short 15min | 5,437 | -707 |
| fresh_v long 2h | 1,580 | -591 |
| fresh_v short 2h | 1,362 | -478 |
| qm long 2h | 108 | -361 |
| qm long 15min | 1,387 | -271 |
| qm short 15min | 1,326 | -208 |
| fresh_v long 4h | 1,061 | -143 |
| qm short 4h | 34 | -139 |
| qm long 1h | 313 | -101 |
| qm long 4h | 29 | -72 |
| fresh_v short 4h | 956 | -36 |
| qm short 1h | 262 | -25 |
| qm short 5min | 3,201 | +122 |
| fresh_v long 12h | 415 | +414 |

Two of the 19 are above zero over the 14 years (fresh_v long 12h and qm short 5min). With 19 strategies tested at once, one or two above zero is what chance alone gives; qm short 5min is not treated as a finding.

### 1e. Why the scalps lose
- Measured 2026 stop distances: M5 $3 to $10 (median $5), M15 $6 to $17 (median $9). Section 0 said "about $1.50 to $5"; that was a guess and it was too low. No 2026 setup had a stop under $1.50.
- Spread of $0.20 on a $5 stop is 0.04R. The scalps lose about 0.08R with no brain, so about half the loss is spread and the rest is the setups themselves at this speed (part of it the same-minute rule in section 0, which counts the stop first).
- The brain moves the scalps from -0.083R to -0.072R. That is not enough to matter and is inside what the shuffled-label brain shows from one half to the other.

### 1f. What ships
- `CMixEngine.mqh`: 8 new strategies (indices 13 to 20), each with its own weight input, **off by default**, so the three `Demo_Rebuild` presets and the E8/The5ers presets behave exactly as before. `MIX_N` 13 to 21.
- `CBrainModel.mqh` regenerated: 60 trees, 1,740 nodes, trained on 450,841 setups. Cut-off 0.4875. Export check: largest difference 1.1e-16 on 2,000 setups; file read back: 0.0e+00.
- `presets/Demo_Brain_10K.set`: now 19 strategies on (the A394 cut-off 0.4913 belonged to the old 11-strategy model and is replaced).
- Last week (30 Nov–4 Dec): 1,425 setups scored, 436 at or above the cut-off (392 scalps, 44 slow). These are orders the EA would try to place; fewer fill.
- Tests: `tests/test_brain_mt5.py` (8), full suite green.

### 1g. Not checked
- Not compiled (no MetaEditor here). The 8 new lines use the same `Def(...)` call as the existing 13.
- The EA rebuilds setups from the last 3,000 closed bars: about 10 days on M5. The port check that this matches the backtest was done on 1h and slower only.
- Broker stop level and order-count limits on the demo for many small pending orders are unknown until it runs.
- As in A394: several trades open at once, the 2% open-risk cap and the Friday rule are not in the backtest.

Run again: `cd 07-trading && python3 research/brain_mt5.py /tmp/gold_m1_stitched_srv.parquet` (about 2 minutes). Demo only. Research only, not investment advice.
