# A386: which strategies does the data support, in the simulator that matches the live account? (5 Dec 2026)

Akhil (5 Dec 2026): "I want the real strategy to be enhanced, make it possible."
Reading taken: A376 chose the bot's strategies with a simulator that A384 has shown over-counted trades (it let
cancelled orders fill). Redo that choice with the simulator that reproduced the 9 live trades, and keep only what
passes. That is the enhancement the evidence can support; nothing is promised beyond what the table shows.

## 0. Runs and pass rule (written and committed before any result)
Simulator: `research/live_gates.py` (A384): 1-minute bars 2009-03 to 2026-12-04, gates from the EA source,
ISM/ADP news by rule, rejected limits, 2R target. Base cost = the demo's: $0.20 spread, no commission.
Stress cost = $0.40 spread plus $0.20 a trade.
Streams: fresh_v and qm, long and short, on 1h, 2h, 4h, 6h, 8h, 12h, 1D = 28.
Order handling: 1h–8h as the live EA (any gate cancels a resting order). 12h and 1D as the rebuilt EA of A376
(a resting order survives rollover, news and spike gates and is cancelled only for the weekend); for these two
timeframes the live-EA handling is run as well and reported (4 streams × 2 = 8 extra runs on the long side and
short side of fresh_v and qm). Trials: 28 + 8 = 36 (count 256 + 36 = 292).
PASS: at least 300 trades; average R at least +0.05 in both halves (to 2017 / from 2018); average R above zero
at the stress cost. Reported beside it, not part of the rule: 2013–June 2019 (the weak stretch A381 found) and
10 Jan–4 Dec 2026 (data no test saw before A383).
With 36 trials one lucky pass is possible, so a pass is called "supported", not "proven"; the clean test stays
the live demo. If the passing set differs from the rebuilt EA (fresh_v long 12h only), the difference is reported
and any EA change waits for Akhil's yes. Demo only. Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `e8a408a`)

**Short answer: 2 of 36 runs pass, and both are the same strategy: fresh_v long 12h. The corrected simulator confirms A376's choice. Every 1h–8h stream, every sell stream and every qm stream fails. Trials count is now 292.**

| Stream | Trades | Win % | Avg R | Total R | To 2017 | From 2018 | At stress cost | 2013–Jun 2019 | 2026 trades | 2026 total R | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fresh_v long 1h | 6,394 | 33.3% | -0.028 | -181.7 | -0.054 | -0.002 | -0.144 | -0.074 | 302 | -33.3 | fail |
| fresh_v short 1h | 6,864 | 31.4% | -0.078 | -536.6 | -0.073 | -0.083 | -0.189 | -0.063 | 330 | +18.8 | fail |
| qm long 1h | 835 | 35.8% | -0.057 | -47.8 | -0.075 | -0.041 | -0.187 | -0.070 | 39 | -7.3 | fail |
| qm short 1h | 895 | 36.4% | -0.013 | -11.6 | +0.011 | -0.039 | -0.116 | -0.077 | 39 | +3.9 | fail |
| fresh_v long 2h | 3,718 | 35.4% | -0.005 | -17.2 | -0.028 | +0.018 | -0.077 | -0.041 | 168 | -27.7 | fail |
| fresh_v short 2h | 3,832 | 34.4% | -0.031 | -117.5 | +0.004 | -0.067 | -0.104 | -0.003 | 191 | +31.4 | fail |
| qm long 2h | 275 | 34.2% | -0.140 | -38.6 | -0.162 | -0.121 | -0.210 | -0.201 | 11 | -4.2 | fail |
| qm short 2h | 358 | 39.1% | -0.045 | -16.1 | -0.033 | -0.057 | -0.089 | -0.008 | 14 | +6.1 | fail |
| fresh_v long 4h | 2,041 | 36.1% | +0.016 | +33.5 | -0.019 | +0.050 | -0.037 | -0.081 | 96 | -18.1 | fail |
| fresh_v short 4h | 1,983 | 36.0% | -0.001 | -2.0 | +0.055 | -0.058 | -0.055 | +0.034 | 112 | +20.2 | fail |
| qm long 4h | 76 | 42.1% | -0.007 | -0.5 | -0.011 | -0.004 | +0.003 | +0.038 | 4 | -0.1 | fail |
| qm short 4h | 110 | 36.4% | -0.127 | -14.0 | -0.133 | -0.122 | -0.150 | -0.012 | 6 | +1.0 | fail |
| fresh_v long 6h | 1,363 | 35.5% | +0.023 | +31.9 | +0.044 | +0.003 | -0.038 | -0.046 | 59 | -15.9 | fail |
| fresh_v short 6h | 1,346 | 34.8% | -0.036 | -48.3 | -0.003 | -0.071 | -0.085 | +0.015 | 66 | +25.4 | fail |
| qm long 6h | 25 | 56.0% | +0.086 | +2.2 | +0.112 | +0.072 | -0.010 | +0.244 | 0 | +0.0 | fail |
| qm short 6h | 50 | 36.0% | -0.106 | -5.3 | -0.149 | -0.066 | -0.120 | +0.085 | 3 | -2.1 | fail |
| fresh_v long 8h | 972 | 37.0% | +0.055 | +53.5 | +0.036 | +0.073 | +0.035 | -0.038 | 46 | -11.8 | fail |
| fresh_v short 8h | 975 | 35.1% | -0.021 | -20.1 | +0.016 | -0.056 | -0.044 | +0.119 | 60 | +20.4 | fail |
| qm long 8h | 21 | 52.4% | +0.087 | +1.8 | -0.192 | +0.785 | +0.131 | -0.043 | 0 | +0.0 | fail |
| qm short 8h | 36 | 27.8% | -0.270 | -9.7 | -0.201 | -0.340 | -0.286 | -0.223 | 2 | -0.3 | fail |
| fresh_v long 12h (order kept through soft gates) | 634 | 39.3% | +0.130 | +82.3 | +0.140 | +0.120 | +0.085 | -0.022 | 28 | -10.8 | PASS |
| fresh_v long 12h (live-EA order handling) | 594 | 40.4% | +0.164 | +97.6 | +0.126 | +0.204 | +0.120 | -0.034 | 24 | -4.2 | PASS |
| fresh_v short 12h (order kept through soft gates) | 651 | 34.7% | -0.008 | -5.0 | +0.078 | -0.096 | -0.035 | +0.090 | 40 | +9.6 | fail |
| fresh_v short 12h (live-EA order handling) | 647 | 36.5% | +0.032 | +20.8 | +0.123 | -0.053 | +0.006 | +0.097 | 42 | +12.9 | fail |
| qm long 12h (order kept through soft gates) | 49 | 38.8% | -0.037 | -1.8 | -0.005 | -0.054 | -0.114 | -0.115 | 4 | -4.0 | fail |
| qm long 12h (live-EA order handling) | 7 | 28.6% | -0.102 | -0.7 | +0.258 | -1.000 | -0.120 | -0.178 | 0 | +0.0 | fail |
| qm short 12h (order kept through soft gates) | 63 | 34.9% | -0.072 | -4.6 | -0.221 | +0.071 | -0.087 | -0.342 | 3 | -1.2 | fail |
| qm short 12h (live-EA order handling) | 19 | 15.8% | -0.343 | -6.5 | -0.213 | -0.419 | -0.352 | -0.225 | 1 | -0.2 | fail |
| fresh_v long 1D (order kept through soft gates) | 323 | 38.4% | +0.096 | +31.1 | +0.026 | +0.160 | +0.088 | +0.016 | 11 | -0.1 | fail |
| fresh_v long 1D (live-EA order handling) | 240 | 42.5% | +0.198 | +47.5 | +0.227 | +0.172 | +0.143 | +0.106 | 9 | +0.8 | fail |
| fresh_v short 1D (order kept through soft gates) | 321 | 34.0% | -0.057 | -18.4 | +0.032 | -0.145 | -0.091 | +0.078 | 16 | +0.8 | fail |
| fresh_v short 1D (live-EA order handling) | 259 | 35.5% | -0.016 | -4.1 | +0.111 | -0.140 | -0.044 | +0.124 | 15 | +5.9 | fail |
| qm long 1D (order kept through soft gates) | 11 | 27.3% | -0.234 | -2.6 | -0.500 | +0.085 | -0.247 | -0.400 | 1 | +2.0 | fail |
| qm long 1D (live-EA order handling) | 2 | 50.0% | +0.500 | +1.0 | n/a | +0.500 | +0.488 | -1.000 | 1 | +2.0 | fail |
| qm short 1D (order kept through soft gates) | 22 | 31.8% | -0.222 | -4.9 | -0.369 | -0.121 | -0.231 | -0.364 | 1 | +0.1 | fail |
| qm short 1D (live-EA order handling) | 2 | 0.0% | -0.569 | -1.1 | -0.138 | -1.000 | -0.581 | n/a | 0 | +0.0 | fail |

### What the numbers say
1. **One strategy is supported: buying fresh_v setups on the 12-hour chart.** 634 trades in 17.7 years (about 3 a month), 39% wins, +0.13R a trade, positive in both halves and at the stress cost. This is what the rebuilt EA of A376 already trades.
2. **It is not a steady earner.** 2013–June 2019: -0.022R a trade. 2026 so far: -10.8R over 28 trades. It buys only, so it earns when gold trends up and gives back when gold falls.
3. **A383's −18.4R for 2026 was too harsh**: it came from the simulator that counted orders the live rules would have cancelled. With live rules 2026 is -10.8R (rebuilt EA's order handling) or -4.2R (live handling). Still a losing year, but half the size.
4. **A376's extra rule (keep 12h orders through rollover and news) does not help**: +0.130R with it, +0.164R without. Not worth a code change now; noted for the next EA edit.
5. **Everything the old live bot trades fails here**, as in A384: the 1h, 2h and 4h streams and both qm streams.

### Limits
- 36 runs, one strategy passing in two variants: supported, not proven. No 2004–2009 holdout is possible in this simulator (minute data starts in 2009).
- Costs are the demo's. A real account adds commission, slippage on stops and swaps on trades held for days.

Run again: `cd 07-trading && python3 research/rebuild_live.py /tmp/gold_m1_stitched.parquet` (about 4 minutes). Numbers: `reports/rebuild-live-rules-2026-12-05.json`. Research only, not investment advice.


## Correction, 5 Dec 2026 (A388)
The MetaQuotes-Demo export used for 2026 is stamped server time minus 2 hours, not UTC, so March–October 2026 bars were one hour off in this run. Re-run on the corrected clock: no verdict changed; 2026 figures moved (12-hour buys at 2R −7.4R instead of −4.2R; rebuilt-EA order handling −15.9R instead of −10.8R; old live mix −57.6R instead of −51.2R); the 9-of-9 live match (winter week) is unchanged. Details: `broker-data-backtest-2026-12-05.md` section 1a.
