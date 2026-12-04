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

## 1. Results (run 5 Dec 2026)

Order of events: the section 0 rules were committed locally (now `7e214fe`) before the grid ran; the push was delayed a few minutes by a merge conflict with the other session. The addendum 0b was pushed (`d4dcd66`) before the scale-out run.

**Short answer: 0 of 106 settings pass. No setting on any timeframe wins 60% of trades and makes money. Every setting that reaches 60% wins loses money. Trials count is now 242.**

### 1a. Grid: win % and average R per trade after cost (longs)

| Timeframe | 2R | 1.5R | 1R | 0.75R | 0.5R | Trades at 2R |
|---|---|---|---|---|---|---|
| 5min | 32% / -0.558 | 38% / -0.582 | 43% / -0.603 | 42% / -0.620 | 34% / -0.653 | 74,138 |
| 15min | 33% / -0.290 | 39% / -0.307 | 47% / -0.335 | 52% / -0.364 | 54% / -0.398 | 24,250 |
| 30min | 33% / -0.203 | 38% / -0.226 | 47% / -0.253 | 53% / -0.273 | 59% / -0.308 | 11,940 |
| 1h | 33% / -0.136 | 39% / -0.152 | 47% / -0.184 | 52% / -0.219 | 59% / -0.259 | 6,070 |
| 2h | 34% / -0.072 | 39% / -0.101 | 47% / -0.135 | 52% / -0.166 | 60% / -0.189 | 3,545 |
| 4h | 35% / -0.012 | 40% / -0.063 | 47% / -0.113 | 53% / -0.129 | 60% / -0.161 | 1,804 |
| 6h | 36% / +0.008 | 40% / -0.040 | 48% / -0.075 | 55% / -0.079 | 60% / -0.137 | 1,232 |
| 8h | 37% / +0.041 | 42% / -0.002 | 49% / -0.063 | 55% / -0.084 | 62% / -0.112 | 920 |
| 12h | 39% / +0.120 | 44% / +0.065 | 52% / +0.006 | 57% / -0.026 | 64% / -0.074 | 591 |
| 1D | 40% / +0.145 | 44% / +0.072 | 53% / +0.034 | 59% / +0.005 | 64% / -0.064 | 295 |

Shorts: all 50 cells are negative after cost (best -0.062R, worst -0.675R); win rates follow the same ladder (about 33% at 2R to about 60% at 0.5R).

### 1b. Scale-out (half off early, the rest to 2R with the stop at entry), longs

| Timeframe | First target | Trades | Win % | Avg R | To 2017 | From 2018 | At $0.80 | Random zones | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 12h | 0.5R | 698 | 60.6% | -0.031 | -0.060 | -0.003 | -0.062 | -0.070 | fail |
| 12h | 0.75R | 663 | 56.6% | +0.018 | -0.014 | +0.048 | -0.013 | -0.038 | fail |
| 12h | 1.0R | 638 | 51.1% | +0.037 | -0.009 | +0.082 | +0.006 | -0.016 | fail |
| 1D | 0.5R | 359 | 61.3% | -0.013 | -0.040 | +0.013 | -0.034 | -0.038 | fail |
| 1D | 0.75R | 334 | 57.5% | +0.029 | -0.023 | +0.081 | +0.008 | -0.001 | fail |
| 1D | 1.0R | 325 | 52.6% | +0.063 | +0.006 | +0.120 | +0.042 | +0.028 | fail |

### 1c. What the numbers say
1. **Win rate is a dial, not an edge.** On every timeframe the win rate climbs from about 33–40% at a 2R target to about 60% at 0.5R, and the profit per trade falls at every step. The ladder is close to the no-edge arithmetic in point 5.
2. **Every cell at or above 60% wins loses money**: −0.06R to −0.19R on 2h–1D, and the scale-out that wins 60.6% (12h) and 61.3% (1D) gives −0.031R and −0.013R.
3. **Lower timeframes are worse at every target**: 1h −0.14R to −0.26R, 15min −0.29R to −0.40R, 5min −0.56R to −0.68R. On 5 minutes the cost is so large against the stop that even a trade that hits a 0.5R target ends below zero, which is why its win rate falls again.
4. **Profit exists only on 12h and 1D longs with far targets.** Best profitable win rates: 12h 1.5R 44.0% (+0.065R), 1D 1R 52.8% (+0.034R, first half −0.029R), 1D scale-out at 1R 52.6% (+0.063R, first half +0.006R). None meets the +0.05R-in-both-halves rule; the 2R versions (38.9% and 40%) stay the strongest.
5. **Why 60% cannot be forced:** with a target of T×risk and no edge, the win rate is about 1/(1+T). 60% needs T ≈ 0.67; then one loss wipes out 1.5 wins and the cost comes on top. A real 60% at 2R would be +0.8R a trade; nothing tested in this project (242 trials) comes near that.

Run again: `cd 07-trading && python3 research/winrate_grid.py /path/xauusd_M1.parquet` then the same with `scale` (about 4 minutes). Numbers: `reports/winrate-60-grid-2026-12-05.json`. Research only, not investment advice.
