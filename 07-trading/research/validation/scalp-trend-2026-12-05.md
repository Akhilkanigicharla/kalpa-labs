# A404: lower-timeframe trades for brain v3, measured against the v3 benchmark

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
