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
