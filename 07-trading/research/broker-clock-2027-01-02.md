# The broker's clock and the tests' clock (A662, 1 January 2027)
Akhil, 25 December: "Fix the time in all the rbians".

## What was wrong
The tests count hours on New York's clock plus 7. The demo broker's server changes its clock on Europe's dates (seen in its own prices: from 26 to 30 October 2026 gold opened at 00:00 instead of 01:00). From the second to the last Sunday of March, and from the last Sunday of October to the first of November, every hour window of the bots was one hour late. The next time is 14 to 28 March 2027.

## The fix
`KSkew()` in ea/kalpa_gold4/KalpaBrain.mqh says how far the two clocks are apart on a date. The formula, the rules, the half hours and both brains' inputs use it in KalpaOne, KalpaGold4, KalpaExtra and KalpaHalf. `InpEuropeClock=false` is for a broker that follows New York. The running bot's 33 setups already convert their time.

## The check (ea/mql_check/clock_check.py), simulated, February 2020 to October 2021
The same prices played twice: on the tests' clock, and with every time put on Europe's clock. Trades in the weeks when the clocks are apart:

| Part | Trades on the tests' clock | The same on Europe's clock, corrected | Not corrected (as it was) |
|---|---|---|---|
| Formula | 11 | 10 | 5 |
| 62 rules | 297 | 274 | 208 |
| Half hours | 312 | 312 | 0 |

What is left differs because the broker cuts its 4-hour and daily candles at other hours in those weeks. That can't be changed from a bot. The other weeks are the same with and without the fix.
