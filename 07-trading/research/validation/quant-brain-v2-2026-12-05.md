# A382: quant brain v2: more inputs, 5-minute charts, pickier choices (5 Dec 2026)

Akhil (5 Dec 2026): "Use brain 10% and winning trades of all the setups, check the strategy and enhance it, also
take trades in the 5-minute range, cross-check thrice, enhance the brain's quantitative abilities, make 48.9% to
at least 60%."
Reading taken: 48.9% is A381's brain at a 1R target keeping its best 10%. Give the brain what winners have in
common as inputs, add the 5-minute streams, let it be far more selective, and see whether the chosen trades win
60% and make money. Target stays 1R (the 48.9% run); 2R is not re-run.

## 0. Pass rules (written and committed before any result)
Streams: A381's 36 plus fresh_v and qm, long and short, on 5min (wait 20 / hold 48 bars) = 40. Same data, cost
($0.40/oz), stand-alone label, walk-forward by year from 2013, model class and settings as A381
(HistGradientBoostingClassifier, defaults, max_iter 200). New: the training set is capped at 600,000 setups drawn
at random (seed 0), because the pool is several times larger.
Inputs: A381's 34 plus 21 new ones, all known when the setup appears:
- setup shape, on the stream's own bars: distance of the close from EMA50, EMA9 slope, signal-bar body share and
  range, how far price must pull back to the level, the last 10 bars' move, place in the 50-bar range (all in ATR
  units or shares), ATR14/ATR100, stop size in ATR, bars since the stream's previous setup, setups in its last
  50 bars;
- hot or cold strategy: share of winners among the stream's last 20 stand-alone trades that had ended by then;
- trend alignment: side × gold's 24-hour, 5-day and 20-day return;
- other markets (HistData M1 silver, EURUSD, USDJPY, read 2 hours late to rule out any clock mismatch between
  data vendors): silver 24-hour return, gold/silver ratio 5-day change, euro and yen 24-hour and 5-day returns.
Choice rule: trade a setup when its score is above the 90th, 95th, 98th or 99th percentile of the training-year
scores (B10, B5, B2, B1) → 4 trials (count 248 + 4 = 252). Chosen setups go through the EA-order simulator.
PASS: at least 300 trades in 2013–2026; win rate at least 60%; at least +0.05R after cost in both halves (to
June 2019 / from July 2019); above zero at $0.80; average R above the no-brain result in both halves.
Three cross-checks, reported whatever they show:
1. Leak test: the inputs of setups before 2015-12-01 computed from data cut off at 2016-01-01 must equal the
   same inputs computed from the full data (if not, the brain is seeing the future and the run is void).
2. A brain trained on shuffled labels must add nothing.
3. Stability: the best pick's win rate year by year, and the win rate of all scored setups by score band.
If something passes: the next step is running the model beside the EA on the demo. If nothing passes: say so.
Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `095dc2f`)

**Short answer: 0 of 4 pass. The brain lifts the pool from 44.4% to 49.5% wins and stops there: its best 10%, 5%, 2%, 1% and 0.5% all win about 49%. It can remove bad setups until what is left is a coin flip; it cannot find setups that win 60%. Trials count is now 252.** The brain scored 1,447,873 setups with 56 inputs (A381 had 35, not 34 as section 0 says; 21 are new).

### 1a. Chosen setups through the EA-order simulator (1R target, 2013–2026, after $0.40 cost)

| Run | Trades | Win % | Avg R | To Jun 2019 | From Jul 2019 | At $0.80 | Verdict |
|---|---|---|---|---|---|---|---|
| No brain, every setup on 40 streams | 295,917 | 44.4% | -0.473 | -0.603 | -0.347 | -0.890 | reference |
| Brain keeps its best 10% | 50,960 | 49.5% | -0.246 | -0.298 | -0.202 | -0.486 | fail |
| Best 5% | 26,564 | 49.5% | -0.213 | -0.250 | -0.182 | -0.423 | fail |
| Best 2% | 11,061 | 49.5% | -0.185 | -0.195 | -0.174 | -0.368 | fail |
| Best 1% | 5,843 | 48.8% | -0.174 | -0.157 | -0.197 | -0.338 | fail |
| Brain trained on shuffled labels, best 10% | 46,835 | 45.3% | -0.415 | -0.529 | -0.310 | -0.779 | reference |

### 1b. Cross-checks
1. **Leak test: clean.** 31,028 setups before Dec 2015, 56 inputs each, computed once from the full data and once from data cut off at 1 Jan 2016: 0 inputs differ. The brain is not seeing the future.
2. **Shuffled labels: nothing.** The scrambled brain gives 45.3% wins and -0.415R, close to no brain (44.4%, -0.473R). The real brain reaches 49.5% and −0.246R, so its lift is real.
3. **Stability.** Best 1% by year (years with 50+ trades): win rate from 40% to 66%, 2 of 13 years above zero. By score band, every scored setup traded on its own:

| Score band | Setups | Win % | Avg R | Share on 4h charts or slower |
|---|---|---|---|---|
| top 0.5% | 4,804 | 49.4% | -0.146 | 16% |
| top 1% | 9,609 | 49.1% | -0.170 | 15% |
| top 2% | 19,218 | 49.2% | -0.190 | 13% |
| top 5% | 48,045 | 49.5% | -0.225 | 10% |
| top 10% | 96,091 | 49.3% | -0.252 | 8% |
| all | 960,912 | 44.5% | -0.461 | 3% |

### 1c. What the numbers say
1. **The win rate hits a ceiling just under 50%.** With a 1R target, a trade with no edge wins half the time before cost. The brain gets the chosen trades up to that line and no further, however picky it is. Picking harder only lowers the cost drag (−0.25R → −0.15R), mostly by moving to slower charts.
2. **Adding the 5-minute charts made the pool worse** (no brain −0.473R against −0.274R without them in A381). The brain still takes many 5-minute setups, and they are the costliest.
3. **The 21 new inputs did not raise the ceiling**: A381 reached 48.9% with 35 inputs, v2 reaches 49.5% with 56.
4. **What 60% would need:** real knowledge of direction at the moment of entry. Across A364–A382 (252 trials: price patterns, sessions, news, rates, dollar, fear, war-risk, silver, currencies, machine learning) nothing has shown that for gold on these timeframes.

Run again: `cd 07-trading && python3 research/quant_brain2.py /path/xauusd_M1.parquet /tmp/hx` (about 7 minutes). Numbers: `reports/quant-brain-v2-2026-12-05.json`. Research only, not investment advice.
