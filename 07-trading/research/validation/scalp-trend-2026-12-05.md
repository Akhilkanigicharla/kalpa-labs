# A406: lower-timeframe trades for brain v3, measured against the v3 benchmark

Akhil, 5 Dec 2026: "Use this as bench mark and take trades in smaller time frame as well scalping enhance brain to that level to make more money".

**Benchmark (A403)**: 12h buy + Donchian H4, 1,351 trades, 76 a year, +0.143R a trade, about +11R a year, worst drop 26.9R; E8 replay at 0.50% risk: 179 of 186 pass, median 1.6 years.

## 0. Rules, written before any result (trials 384 to 391)

Already tested and losing after spread on M5/M15: MSNR limit orders (A395), opening-range breakout and Bollinger mean reversion (A401). Not repeated. What is tested here is the idea that does work, the trend breakout, taken down the timeframes.

**Eight rules**: Donchian 20/10 with a 2 x ATR(20) stop, exactly as A401, on H1, M30, M15 and M5; each one twice:
- **plain**: every breakout, both sides;
- **with the H4 trend**: only breakouts on the side of the current H4 Donchian trade (after an H4 20-bar breakout and until its 10-bar exit; no H4 trade open = no lower-timeframe trade).

Same simulator and costs as A401 (market orders, spread $0.20, gates, 1-minute data March 2009–4 Dec 2026, stop first inside a minute, stops under $1.50 skipped).

**Pass rule for a rule (same as A401)**: 200+ trades; average R above zero in both halves, over the last two years, and with the spread doubled.

**Joining the brain**: every passer joins the v3 universe; if both versions of one timeframe pass, only the one with the higher average R joins.

**"More money" rule**: the enlarged universe must make more R a year than the benchmark **and** pass at least as many E8 challenges at 0.50% risk as the benchmark's 179 of 186. It is also replayed at 0.25% risk, because more trades open at once need a smaller size. If the enlarged universe fails this, the benchmark stays as it is and that is the result.

Nothing here is in the EA yet. Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `c28fcc6`; the item was first numbered A404, which lane B had already taken, and is A406)

**Short answer: the benchmark stays. The trend edge shrinks step by step as the timeframe gets shorter and is gone below one hour: H4 +0.141R, H1 +0.044R, M30 -0.034R, M15 -0.093R, M5 -0.126R. One lower-timeframe rule passes (H1 breakouts in the direction of the H4 trend, +0.047R). Added to brain v3 it makes more R a year (+14.7R against +10.8R) but more than doubles the worst drop (61R against 27R) and passes far fewer E8 challenges at the same size (128 of 186 against 179). By the rule written before the run, that is not more money.**

### 1a. The eight rules, March 2009–4 Dec 2026

| Rule (Donchian 20/10) | Trades | A week | Win % | Avg R | To 2017 | From 2018 | Last two years | Spread $0.40 | Median risk 2026 at 0.01 lot | Rule |
|---|---|---|---|---|---|---|---|---|---|---|
| 1h plain | 2,950 | 3.2 | 31.7% | +0.044 | +0.033 | +0.054 | +0.149 | +0.015 | $38 | **PASS** |
| 1h with H4 trend | 1,495 | 1.6 | 30.8% | +0.047 | +0.051 | +0.044 | +0.243 | +0.016 | $39 | **PASS** |
| 30min plain | 6,103 | 6.6 | 27.3% | -0.034 | -0.042 | -0.027 | +0.112 | -0.081 | $25 | fail |
| 30min with H4 trend | 2,618 | 2.8 | 28.5% | +0.028 | -0.011 | +0.069 | +0.260 | -0.020 | $25 | fail |
| 15min plain | 10,822 | 11.7 | 26.1% | -0.093 | -0.139 | -0.050 | -0.004 | -0.155 | $17 | fail |
| 15min with H4 trend | 4,372 | 4.7 | 26.8% | -0.050 | -0.081 | -0.021 | -0.028 | -0.108 | $17 | fail |
| 5min plain | 23,624 | 25.6 | 27.5% | -0.126 | -0.154 | -0.106 | -0.057 | -0.205 | $10 | fail |
| 5min with H4 trend | 9,237 | 10.0 | 27.9% | -0.103 | -0.129 | -0.084 | -0.025 | -0.184 | $10 | fail |

- The H4-trend filter helps at every timeframe (it lifts M30 from -0.034R to +0.028R) but not enough to carry M30, M15 or M5 over the spread.
- Why: a 2 x ATR stop is about $78 on H4, $39 on H1, $17 on M15 and $10 on M5. The $0.20 spread is 0.3% of the H4 stop and 2% of the M5 stop, and the same trend move is cut into more, noisier pieces.

### 1b. Benchmark against benchmark + H1 with the H4 trend

| Universe | Trades | A year | Win % | Avg R | R a year | Worst drop | Years up | 2026 |
|---|---|---|---|---|---|---|---|---|
| Benchmark (v3) | 1,351 | 76 | 36.8% | +0.143 | +10.8R | 26.9R | 15 of 18 | +8.0R |
| Benchmark + H1 with H4 trend | 2,846 | 161 | 33.7% | +0.093 | +14.7R | 61.2R | 13 of 18 | +32.3R |

| E8 Pro $10K replay, 186 starts | Passed | Failed | Idle | Still open | Median time to pass |
|---|---|---|---|---|---|
| Benchmark, 0.50% risk | 179 (96%) | 5 | 2 | 0 | 1.6 years |
| Enlarged, 0.50% risk | 128 (69%) | 58 | 0 | 0 | 0.5 years |
| Benchmark, 0.25% risk | 178 (96%) | 0 | 0 | 8 | 3.2 years |
| Enlarged, 0.25% risk | 175 (94%) | 7 | 0 | 4 | 1.7 years |

- The H1 trades are the same trend as the H4 trades, taken more often. When the trend fails they lose together, which is where the 61R drop comes from.
- At half the size (0.25%) the enlarged universe passes about as often and as fast as the benchmark does at 0.50% (175 against 179; 1.7 against 1.6 years). So the extra trades buy nothing: the account ends in the same place with more orders.

### 1c. Where lower timeframes stand after today
- Tested on M5/M15 with spread and gates: MSNR limit orders (8 strategies), opening-range breakout (2), Bollinger mean reversion (3), trend breakout plain and with the H4 trend (4). 17 rules, none above zero after spread.
- Not tested and outside what this account can do: anything that needs a tighter spread than $0.20, order-book data or sub-minute execution.

### 1d. Notes
- The H4 state used by the filter flips straight to the other side when an exit bar is also a 20-bar breakout the other way; the H4 trade list skips that same-bar reversal. A small difference in a rule that failed to add money anyway.
- Trials to date: 391.

Run again: `cd 07-trading && python3 research/scalp_trend.py /tmp/gold_m1_stitched_srv.parquet` (about 1 minute). Enlarged list: `scalp-trend-enlarged-trades-2009-2026.csv`. Research only, not investment advice.
