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
