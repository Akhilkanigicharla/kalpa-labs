# A495: chart patterns as inputs of the gold ML gate (Akhil, 18 Dec 2026 02:53: "Add those to gold ml brain"). Trial 634

"Those" = the 14 patterns of his screenshot (A494). A second reel sent at the same minute ("10 trading chart
patterns", The Green Candle, 15 s, no speech) shows cup and handle, hammer, bullish scallop, W (double bottom) and
M (double top) in the 6 frames read; W, M and hammer are covered here, cup and handle and scallop are not coded
(rounded shapes need many free choices; they would be curve fitting without a rule from the reel).

## 1. Rules, written before any result

**Why inputs, not new trades.** As stand-alone trades 13 of 14 failed and the bull flag failed the money test (A494).
The ML gate is where the brain weighs evidence, so the patterns are offered to it as evidence about a trade it is
already judging. The ML decides if they matter.

**Inputs (4), from hourly bars that closed at or before the trade's entry time (no look-ahead):** the number of
pattern signals in the 6 hours before entry, from `fourteen_patterns.detect` (same shapes and numbers as A494, plus
the double top as the mirror of the double bottom):
1. `pat_with_candle`: hammer, engulfing, star in the trade's direction.
2. `pat_against_candle`: the same against it.
3. `pat_with_chart`: double, triple, head and shoulders, triangle, flag, Wolfe in the trade's direction.
4. `pat_against_chart`: the same against it.

**Trades and method.** Lower-timeframe members, 2009-2026, walk-forward by year, same ensemble as A429/A471.
**M1 skill:** within-member AUC with 27 inputs vs 23. Pass: gain >= +0.020 and above 5 controls where the 4 inputs
are shuffled between trades. **M2 money in R:** gate I1 with each model on the same out-of-sample trades. Pass:
higher total R and higher average R than the 23-input gate. (A471 lesson: skill alone is not enough.)

**What happens next.** Both pass = "helps": it is built into the EA as a switch and demo-tested. Otherwise the result
is shown to Akhil first: he asked before seeing A494's numbers, a live demo is running with daily checks, and the
last inputs added without a pass (news tone, A471) cut the gate's profit by 60%. It is ported only if he says so
again after seeing this. Trial count 633 -> 634.

## 2. Results (18 Dec 2026)

7,928 lower-timeframe trades scored out of sample, 2009-2026; 48% had at least one pattern in the 6 hours before entry.

| | 23 inputs (v1.2) | 27 inputs (with patterns) |
|---|---|---|
| M1 skill (AUC) | 0.5762 | 0.5780 (+0.002; needed +0.020; shuffled controls 0.5752 to 0.5778) |
| M2 trades kept by the gate | 3,532 | 3,509 |
| M2 total R of kept trades | +838.7 | +832.6 |
| M2 average R of kept trades | +0.2374 | +0.2373 |

**M1 fail, M2 fail. Verdict: no proven gain; not ported until Akhil decides.** The patterns change almost nothing:
the gain is the size of the shuffled controls (one control scored 0.5778 with the inputs on the wrong trades), and
the gate keeps nearly the same trades for 6 R less. Unlike the news tone (A471) they do no real harm either.
The ML already sees what the patterns describe: its price inputs (trend, range, where the bar closed) carry the
same information. Trial count 634. The EA and the demo are unchanged.
