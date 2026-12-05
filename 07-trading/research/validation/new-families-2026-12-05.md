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
