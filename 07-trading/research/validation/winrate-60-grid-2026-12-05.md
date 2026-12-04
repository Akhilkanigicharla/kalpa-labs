# A380: can the bot win 60% of its trades and still make money? Lower timeframes included (5 Dec 2026)

Akhil (5 Dec 2026): "Make that 44 to 60, do it, break all the limits, trade in lower time frames also."
Reading taken: find a setting of the bot's own entry that wins at least 60% of trades AND makes money after
costs, on any timeframe from 5 minutes to 1 day. A win = a trade that ends above zero after cost.

## 0. Pass rules (written and committed before any result)
Data and engine exactly as A376: gold M1 2009-03 to 2026-01 in broker server time, EA order
(`research/ea_order.py`: one pending limit at a time, zones that appear while busy are ignored), cost $0.40/oz.
Entry: fresh_v (key level flips to support, limit at the level, stop 1 ATR beyond, EMA9 filter).
Grid: timeframes 5min, 15min, 30min, 1h, 2h, 4h, 6h, 8h, 12h, 1D × side long, short × target 2R, 1.5R, 1R,
0.75R, 0.5R = 100 cells. Wait/hold bars as in A375/A376 (5min uses the 15min values 20/48).
36 cells were already run (2R on 15min–1D in A375/A376, 12h long 1.5R and 1R in A379): 64 new trials
(count 172 + 64 = 236). With 100 cells, a few will look good by luck, so a pass needs every one of:
- at least 300 trades and a win rate of at least 60%;
- at least +0.05R after cost in both halves (to 2017 / from 2018);
- above zero at $0.80 cost;
- the next-nearer and next-further target on the same timeframe and side are also above zero after cost;
- the average of 5 random-zone runs (same count, same rules) is below the real result.
Also reported for every timeframe: the best cell that meets Akhil's earlier 44% bar with profit.
A pass goes to the 2004–2009 holdout before anything is built; a build goes to the demo only.
If no cell passes: say so, and show the trade-off between win rate and profit. Research only, not advice.

## 0b. Addendum, written after the grid in section 1a and before the scale-out run
The grid shows that a nearer target alone cannot give 60% wins with profit. One more honest route is left:
take part of the trade off early and let the rest run ("scale-out"). Fixed rules, no tuning:
half the position closes at a first target of 0.5R, 0.75R or 1R; the stop of the other half then moves to the
entry price from the next bar; the other half exits at 2R, at the entry price, or at the time limit.
Run only where the 2R version is above zero (12h long and 1D long): 6 trials (count 236 + 6 = 242).
PASS as in section 0 (300 trades, 60% wins, +0.05R in both halves, above zero at $0.80, the neighbouring
first-target levels above zero, 5 random-zone runs below the real result). 1D long has 295 trades at 2R and
may fall short of 300; it is reported either way.
