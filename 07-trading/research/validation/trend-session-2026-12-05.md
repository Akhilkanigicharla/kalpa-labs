# A413: the two things that work (H4 trend + Asia/London entries) taken down to M30, M15 and M5

Akhil, 5 Dec 2026: "think out of box use best techniques and make bot profitable in all the time frames".

What today's tests say about why small timeframes lose: every fast rule pays the same $0.20 spread on a much smaller move. Two things did improve results wherever they were tried: trading only on the side of the H4 trend (A406: lifted every timeframe) and entering in the Asia or London session rather than New York (A411: benchmark New York entries +0.003R, the rest +0.229R, in both halves). They have never been used together, and the session effect has never been checked on M30, M15 or M5. That is the test.

## 0. Rules, written before any result (trials 413 to 419)

Same simulator, data and costs as A401 (1-minute gold March 2009–4 Dec 2026, market orders, spread $0.20, gates, stop first inside a minute, stops under $1.50 skipped, one trade at a time per rule).

**Common filter for all seven rules**: only on the side of the current H4 Donchian trend (A406's state), and only entries between 00:00 and 15:59 server time (Asia and London sessions).

**Family T, breakout with the trend (trials 413–416)**: Donchian 20/10, stop 2 x ATR(20), on H1, M30, M15, M5.

**Family P, pullback with the trend (trials 417–419)**: on M30, M15, M5: in an H4 uptrend, a bar closing under the lower Bollinger band (20, 2.0) = buy; target = the 20-bar average at entry; stop the same distance the other way; out after 12 bars. Mirror in an H4 downtrend.

**Pass rule (A401)**: 200+ trades; average R above zero in both halves (to 2017, from 2018), over the last two years, and with the spread doubled.

**Joining the brain**: passers join the v3 benchmark (one per timeframe: the higher average R if both families pass). The enlarged brain must meet the more-money rule on the E8 replay (A406: more R a year and no fewer than 179 of 186 passes at 0.50% risk); it is also replayed at 0.25%.

**Said now**: the session effect was found in this project's own data today. Its use on M30/M15/M5 is new, but the H1 rule here overlaps the table it was found in, so an H1 pass counts for less. If no small timeframe passes with both filters on, the conclusion is that this account's spread, not the method, is what stops M5 and M15 from paying, and the next step is a cheaper account, not another model.

Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `3dcd01e`)

**Short answer: with both filters on, H1 passes (+0.064R) and M30 is positive at this account's spread (+0.036R, both halves) but not with any margin: it turns negative if the spread doubles. M15 and M5 still lose, breakout or pullback. A cost sweep shows why and what would change it: the trend pullback on M15 and M5 has a small real edge before costs (+0.05R and +0.03R at zero spread) that survives a spread of about $0.05–0.10 and is gone at this account's $0.20. So it is the cost, as the rules said it would be read. Adding the H1 trades to the benchmark again fails the more-money rule (E8 134 of 186 against 179).**

### 1a. The seven rules (H4 trend + Asia/London entries), March 2009–4 Dec 2026, spread $0.20

| Rule | Trades | A week | Win % | Avg R | To 2017 | From 2018 | Last two years | Spread $0.40 | Median risk 2026 at 0.01 lot | Rule |
|---|---|---|---|---|---|---|---|---|---|---|
| T breakout 1h | 966 | 1.0 | 31.7% | +0.064 | +0.110 | +0.023 | +0.093 | +0.026 | $40 | **PASS** |
| T breakout 30min | 1,835 | 2.0 | 25.7% | +0.036 | +0.047 | +0.026 | +0.155 | -0.021 | $25 | fail |
| T breakout 15min | 3,158 | 3.4 | 24.4% | -0.057 | -0.058 | -0.055 | -0.041 | -0.121 | $16 | fail |
| T breakout 5min | 5,784 | 6.3 | 26.2% | -0.096 | -0.102 | -0.092 | +0.003 | -0.188 | $9 | fail |
| P pullback 30min | 2,418 | 2.6 | 49.1% | -0.027 | -0.032 | -0.022 | +0.051 | -0.088 | $24 | fail |
| P pullback 15min | 4,691 | 5.1 | 49.6% | -0.023 | +0.000 | -0.045 | +0.019 | -0.090 | $17 | fail |
| P pullback 5min | 9,994 | 10.8 | 50.2% | -0.038 | -0.023 | -0.049 | -0.021 | -0.117 | $10 | fail |

- Against A406 (H4 trend only): H1 +0.047R to +0.064R; M30 +0.028R to +0.036R; M15 -0.050R to -0.057R; M5 -0.103R to -0.096R. The session filter helps where there is an edge and does nothing where there is none.

### 1b. Cost sweep (not a new trial: the same seven rules at other spreads; exploratory)

| Rule | Spread $0.00 | $0.05 | $0.10 | $0.20 (this account) | $0.40 |
|---|---|---|---|---|---|
| T breakout 1h | +0.097 | +0.090 | +0.086 | +0.064 | +0.026 |
| T breakout 30min | +0.086 | +0.077 | +0.062 | +0.036 | -0.021 |
| T breakout 15min | +0.016 | -0.003 | -0.023 | -0.057 | -0.121 |
| T breakout 5min | -0.010 | -0.029 | -0.050 | -0.096 | -0.188 |
| P pullback 30min | +0.032 | +0.009 | -0.008 | -0.027 | -0.088 |
| P pullback 15min | +0.053 | +0.035 | +0.015 | -0.023 | -0.090 |
| P pullback 5min | +0.034 | +0.016 | -0.000 | -0.038 | -0.117 |

- Breakouts on M15 and M5 have nothing even at zero spread. Pullbacks with the trend do: M15 +0.053R, M5 +0.034R before costs.
- Break-even all-in cost: about $0.14 an ounce for the M15 pullback, about $0.10 for M5. "All-in" means spread plus commission plus slippage. No account with such costs has been checked; a commission of a few dollars a lot is already $0.03–0.07 an ounce.
- At $0.05 all-in the M15 pullback would make about +0.035R on about 5 trades a week: a small addition, not a second engine.

### 1c. Benchmark against benchmark + H1 (trend + session)

| | Trades a year | Avg R | R a year | Worst drop | Years up | 2026 |
|---|---|---|---|---|---|---|
| Benchmark (v3) | 76 | +0.143 | +10.8R | 26.9R | 15 of 18 | +8.0R |
| Benchmark + H1 | 131 | +0.110 | +14.2R | 56.1R | 13 of 18 | +24.0R |

| E8 Pro $10K replay, 186 starts | Passed | Failed | Idle or open | Median time to pass |
|---|---|---|---|---|
| Benchmark, 0.50% risk | 179 | 5 | 2 | 1.6 years |
| Benchmark + H1, 0.50% risk | 134 | 51 | 1 | 0.6 years |
| Benchmark, 0.25% risk | 178 | 0 | 8 | 3.2 years |
| Benchmark + H1, 0.25% risk | 174 | 5 | 7 | 1.7 years |

- More R a year (+14.2R against +10.8R) and a strong 2026 (+24.0R), but the worst drop doubles and 51 challenges fail at 0.50% risk. More-money rule: **not met**. At 0.25% risk it passes 174 with 5 failures in 1.7 years; the benchmark at 0.50% passes 179 with 5 failures in 1.6 years. Same place, more orders, as in A406.

### 1d. Where this leaves "profitable on all timeframes"
| Timeframe | Best rule found today | Result at this account's spread |
|---|---|---|
| 12h | fresh_v buy (in the bot) | +0.146R |
| H4 | Donchian trend (in the bot) | +0.141R |
| H1 | Donchian with H4 trend, Asia/London | +0.064R, but the same bet as H4: adds risk, not passes |
| M30 | Donchian with H4 trend, Asia/London | +0.036R, no margin for a wider spread |
| M15 | pullback with H4 trend | -0.023R (+0.035R at a $0.05 cost) |
| M5 | pullback with H4 trend | -0.038R (+0.016R at a $0.05 cost) |

Trials to date: 419.

Run again: `cd 07-trading && python3 research/trend_session.py /tmp/gold_m1_stitched_srv.parquet` (about 2 minutes). Research only, not investment advice.
