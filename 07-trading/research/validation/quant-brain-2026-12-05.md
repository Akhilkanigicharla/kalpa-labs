# A381: a quant brain that picks which setups to trade (5 Dec 2026)

Akhil (5 Dec 2026): take all the winning strategies and use an AI brain that selects the strategy based on the
market and all the data: session (Asian and the others), human sentiment, war, interest rates, CPI, each
country's news; think like an expert in every aspect, to push it to 60%.

Reading taken: build one model (the "brain") that sees every setup of the bot's strategies on every timeframe at
the moment it appears, together with the market's state, and decides trade / skip. Test it only on years it was
not trained on. Target: 60% winning trades with profit after cost.
What differs from A364 (ML filter) and A366 (AI mind): those filtered trades from the old biased simulator or
from two pullback entries; this one chooses among all setups first and the EA-order simulator then trades only
the chosen ones, so the result is what a live bot could do.

## 0. Pass rules (written and committed before any result)
Setups: fresh_v and qm zones (`research/ea_order.py`), long and short, on 15min, 30min, 1h, 2h, 4h, 6h, 8h, 12h,
1D = 36 strategy streams. Gold M1 2009-03 to 2026-01, broker server time, cost $0.40/oz.
What the brain sees for each setup, all known when the setup appears:
- the stream (timeframe, entry type, side), stop size as % of price;
- clock: hour (UTC), day of week, session (Asia 22–07, London 07–13, New York 13–22 UTC);
- gold itself: return over 4 h, 24 h, 5, 20 and 60 days, 20-day volatility, distance from the 60-day high,
  H1 volatility regime (ATR14 / its 500-bar median);
- rates and dollar (FRED, value of two days before; VIX one day before): VIX and its 5-day change (the fear
  gauge; CNN's fear-and-greed index cannot be downloaded here), broad dollar index 5- and 20-day change, 10-year
  real yield level and 5- and 20-day change, 10-year yield 5-day change, Fed funds rate and its 90-day change;
- war and tension: Caldara–Iacoviello daily geopolitical-risk index, one day before, and its 7-day / 30-day ratio;
- news calendar (637 high-impact US events: jobs, CPI, FOMC and others in the file): minutes to the next event
  and since the last one, overall and per event type.
Label for learning: the setup traded on its own ends above zero after cost. Model: scikit-learn
HistGradientBoostingClassifier, defaults, max_iter 200, no tuning. Walk-forward: for each year from 2013, train
on setups whose trade had ended before 1 January of that year, then score that year's setups.
Choice rule: trade a setup when its score is above the 70th (B30) or 90th (B10) percentile of the scores on the
training years. The chosen setups then go through the EA-order simulator, stream by stream.
Trials: targets 2R and 1R × B30, B10 = 4 (count 242 + 4 = 246).
PASS: at least 300 trades in 2013–2026; at least +0.05R after cost in both halves (to June 2019 / from July
2019); above zero at $0.80; average R above the no-brain result (all setups, same years) in both halves.
Akhil's bar on top: win rate at least 60%. Reported too: a brain trained on shuffled labels (should add nothing).
Known limits, stated now: the dollar index and the geopolitical index are published with a delay in real life
(days to weeks), so a live bot would see them later than this test assumes; non-US news is not in the file.
If something passes: next step is a way to run the model beside the EA, on the demo only. If nothing passes: say so.
Research only, not investment advice.

## 0b. Addendum, written after the 4 runs in section 1a and before this run
The brain lifts every pool but the pool as a whole loses, because most of its setups are on fast timeframes.
One question is left that matters for the live bot: does the same brain improve the one stream that makes money
(fresh_v long 12h)? Fixed rule: the same walk-forward scores and the B30 cut-off, applied to that stream only,
at 2R and at 1R = 2 trials (count 246 + 2 = 248). PASS: at least 200 trades in 2013–2026 (one stream has fewer
setups than the pool), at least +0.05R in both halves, above zero at $0.80, and average R above the stream's own
no-brain result in both halves. Akhil's bar on top: win rate at least 60%.
