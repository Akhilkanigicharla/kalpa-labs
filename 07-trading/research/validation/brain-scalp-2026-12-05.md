# A395: scalping (5-minute and 15-minute) added to the quant brain inside MT5

Akhil, 5 Dec 2026: "I ask brain to take scalping as well why you skipped it". A394 put the brain on the EA's 11 strategies (1h to 12h) and left 5-minute trading out because the EA had no code for it. This item adds it.

## 0. Design and rules, written before any result (trial 352)

**What is added to the EA**
- 8 new strategies: the same two setups the EA already trades (fresh_v and qm), long and short, on M5 and M15. EA indices 13 to 20.
- Order life is the 1h strategies' own numbers, not tuned: a limit order waits 20 bars and a trade is closed after 48 bars (M5: 100 minutes / 4 hours; M15: 5 hours / 12 hours).
- Everything else is the EA's existing code path: gates (rollover, news, spike, weekend), minimum stop of $1.50 or 3 x spread, sizing, daily stop.

**Brain**
- Same 15 inputs, same model settings (60 trees, 15 leaves), same rule (trade a setup when its score is in the top 30% of training scores), same 1R target as A394. Retrained on all 19 strategies. Nothing else is changed or tried.
- Setups whose stop is nearer than $1.50 are never traded by the EA, so they are left out of training and of every run below.

**Backtest (live-matched simulator, A384)**
- 1-minute data in server time, 2013 to 4 Dec 2026 (walk-forward: each year is scored by a brain trained only on setups that ended before that year). Spread $0.20, zero commission, 0.01 lot.
- Three runs, as in A394: no brain, brain, brain trained on shuffled labels. Each is reported for all 19 strategies and split into scalping (M5 + M15) and slow (1h to 12h).

**What counts as skill (decided now)**
- The brain's average R is above zero in both halves (to June 2019, from July 2019), and at least 0.02R above the shuffled-label brain's.
- Anything else is reported as "no measured skill". The demo preset is built either way, because Akhil asked to see it run live, with the result written in its header.

**Known limits, stated before the run**
- Inside one minute the simulator cannot see whether stop or target came first; when both are inside the same minute it counts the stop. Scalping stops are small, so this makes the scalping result somewhat too pessimistic.
- Real spread on M5 moves around; $0.20 is the measured average on the demo. A $2 stop pays 0.1R in spread.
- At 0.01 lot a scalp risks about $1.50 to $5, a 12h trade about $74, so dollar totals are dominated by the slow trades. R is the fair comparison.
- Not compiled here (no MetaEditor). Demo only. Research only, not investment advice.
