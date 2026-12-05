# A401: five new strategy families for the quant brain (beyond the 19 MSNR strategies)

Akhil, 5 Dec 2026: "add more strategy to the existing 19 ... quick wins in lower time frame and good trades in higher time frame ... use best quantitative techniques ... real numbers".

On "earlier bot was 100% pass": that number is in the roadmap (A346, 26 Nov: "pass 100%"). It came from the old simulator, which A375 (4 Dec) showed was wrong: it made +0.23R a trade on data with no edge in it. The 100% was never real; every number since A384 comes from the simulator that reproduces the 9 live trades.

## 0. Rules, written before any result (trials 367 to 375)

All 19 current strategies are one idea (MSNR levels with limit orders). The brain cannot find skill among strategies that all lose, so the test here is new ideas of a different kind: breakout, trend following, mean reversion and session drift. Standard published rule families with their usual textbook settings; nothing is tuned.

Times are MT5 server time (New York + 7 h). Market orders at the next minute's open; a buy pays the $0.20 spread on entry, a sell pays it on exit. No entry while the EA's gate is shut (rollover, news, spike, weekend). One trade at a time per strategy. Stops and targets checked on 1-minute bars; if both fall in one minute the stop counts. Data: 1-minute gold, March 2009 to 4 Dec 2026.

| # | Family | Rule |
|---|---|---|
| 1 | Opening-range breakout, London | Range = 10:00–10:59. From 11:00 to 15:00: first 1-minute close above the range high = buy, below the low = sell. Stop at the other side of the range, target 1R, out at 18:00. One trade a day. |
| 2 | Opening-range breakout, New York | Same with range 16:30–17:29, entries 17:30–20:00, out at 22:00. |
| 3 | Trend breakout H4 (Donchian 20/10) | Buy when an H4 bar closes above the highest high of the previous 20 bars; stop 2 x ATR(20); exit when an H4 bar closes below the lowest low of the previous 10. Mirror for sells. |
| 4 | Trend breakout D1 (Donchian 20/10) | Same on daily bars. |
| 5 | Mean reversion M5 with trend (Bollinger 20, 2.0) | In an H1 uptrend (close above EMA200): M5 close under the lower band = buy; target = the M5 20-bar average at entry; stop the same distance below; out after 12 bars. Mirror in a downtrend. |
| 6 | Mean reversion M5 without the trend filter | As 5, both sides, no H1 condition. |
| 7 | Mean reversion M15 with trend | As 5 on M15 bars (out after 12 bars = 3 hours). |
| 8 | Overnight drift, long | Buy at 00:30, close at 10:00; stop 1.5 x ATR(14) of H1. |
| 9 | Day session, long (control for 8) | Buy at 10:00, close at 23:30; same stop. |

**Pass rule**: at least 200 trades; average R above zero in both halves (to Dec 2017, from Jan 2018), over the last two years, and with the spread doubled to $0.40. Strategy 8 must also beat its control (9) by 0.05R, because gold rose over the period and any buy-only rule gains from that; for the same reason buys and sells are reported separately for every family.

**What a pass means**: a candidate, nothing more. Nine tries will throw up a lucky pass about as often as not. A passer is then ported to the EA and run through the live-matched simulator and the demo before the brain is retrained with it. No passer = said plainly.

"Every trade profit" is not a result any method can give; the measure is average R after costs. Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `ca0ece3`)

**Short answer: one of the nine rules passes: the H4 trend breakout (Donchian 20/10). 753 trades, +0.141R a trade after spread, positive in both halves, in the last two years (+0.343R) and with the spread doubled; 14 of 18 years up, 2026 included (+10.4R). The fast families all lose after spread: opening-range breakouts and Bollinger mean reversion on M5/M15. So the honest finding is the opposite of "quick wins on low timeframes": on this broker's costs the money is in the slow trades.**

### 1a. All rules, March 2009–4 Dec 2026, spread $0.20, gates on

| Rule | Trades | A week | Win % | Avg R | To 2017 | From 2018 | Last two years | Spread $0.40 | Buys: n / R | Sells: n / R | Rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 ORB London | 4,222 | 4.6 | 49.5% | -0.010 | -0.018 | -0.003 | +0.025 | -0.054 | 2,090 / -0.044 | 2,132 / +0.022 | fail |
| 2 ORB New York | 3,350 | 3.6 | 46.1% | -0.026 | -0.043 | -0.009 | -0.024 | -0.055 | 1,762 / -0.033 | 1,588 / -0.018 | fail |
| 3 Donchian H4 | 753 | 0.8 | 34.4% | +0.141 | +0.102 | +0.182 | +0.343 | +0.133 | 401 / +0.234 | 352 / +0.036 | **PASS** |
| 4 Donchian D1 | 93 | 0.1 | 36.6% | +0.108 | -0.255 | +0.328 | +1.087 | +0.111 | 51 / +0.487 | 42 / -0.351 | fail |
| 5 Bollinger M5 with trend | 19,859 | 21.5 | 50.6% | -0.032 | -0.023 | -0.039 | -0.025 | -0.105 | 10,721 / -0.030 | 9,138 / -0.034 | fail |
| 6 Bollinger M5 no trend filter | 41,847 | 45.3 | 49.3% | -0.048 | -0.044 | -0.051 | -0.028 | -0.119 | 20,406 / -0.050 | 21,441 / -0.047 | fail |
| 7 Bollinger M15 with trend | 8,276 | 9.0 | 50.0% | -0.022 | +0.003 | -0.045 | -0.027 | -0.081 | 4,567 / -0.024 | 3,709 / -0.019 | fail |
| 8 Overnight long | 73 | 0.1 | 46.6% | -0.062 | +0.000 | -0.323 | -0.323 | -0.082 | 73 / -0.062 | 0 / n/a | fail |
| 8b Overnight long from 01:05 | 3,639 | 3.9 | 49.5% | +0.029 | +0.027 | +0.031 | +0.058 | -0.002 | 3,639 / +0.029 | 0 / n/a | fail |
| 9 Day long (control) | 3,593 | 3.9 | 27.5% | -0.061 | -0.115 | -0.006 | +0.134 | -0.108 | 3,593 / -0.061 | 0 / n/a | fail |

- **Rule 8 could not trade as written**: gold is shut from 00:00 to 01:00 server time, so only 73 days had a price at 00:30. Rule 8b (entry 01:05) was added after seeing that and is a tenth trial (376). It is positive in both halves (+0.029R) and beats its control by 0.09R, but goes to -0.002R when the spread is doubled, so it fails the rule.
- Opening-range breakout London is the nearest miss among the fast rules (-0.010R; +0.025R in the last two years) and fails on the first half and on doubled spread.

### 1b. The passer: Donchian H4
- 753 trades in 17.7 years (about 43 a year), win rate 34.4%, average +0.141R, total +106R, $2,027 at 0.01 lot.
- Years up: 14 of 18. Worst drop 16.5R. Losing years: 2009 (-2.8R), 2010 (-3.0R), 2012 (-10.3R), 2018 (-11.0R).
- Buys +0.234R (401), sells +0.036R (352): most of the gain is on the buy side, in a period when gold rose about fourfold. The sells are near zero, not negative.
- It is slow and low-win-rate by nature: a trade is held a median of 4 days and two in three trades lose a little while one in three wins big. Median risk at 0.01 lot in 2026: $78.
- Every trade: `new-families-trades-donchian-h4-2009-2026.csv`.

### 1c. How much to trust the pass
1. Ten rules were tried; one lucky pass in ten is quite possible. In its favour: both halves, both stress tests and 14 of 18 years agree, and trend following on commodities is one of the oldest published effects, not something found by search here.
2. Settings next to 20/10 have not been tried. If 15/8 and 30/15 disagree, the pass is luck.
3. This simulator is new (market orders). It shares the data, spread and gates with the live-matched one but has not itself been matched to live trades.
4. Trades are held over weekends; the EA's Friday rule and E8's limits are not in this run.

### 1d. What happens next (not done in this item)
- Port Donchian H4 to the EA as strategy 21 (it needs stop-entry or market orders and an exit on the 10-bar low, which the EA's limit-order engine does not have), re-run it in the live-matched simulator, check 15/8 and 30/15, then demo.
- Only then retrain the brain with it. A brain choosing between the 12h strategy (+0.17R) and this one (+0.14R) has something real to work with; a brain choosing among 19 losing strategies did not.

Run again: `cd 07-trading && python3 research/new_families.py /tmp/gold_m1_stitched_srv.parquet` (about 1 minute). Research only, not investment advice.
