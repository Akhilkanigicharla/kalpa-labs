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

## 1. Results (run 5 Dec 2026; section 0 pushed first in `f602537`, addendum 0b in `a078269`)

**Short answer: 0 of 6 pass. The brain is real (it beats its own shuffled-label twin every time) but small: it adds 1 to 3 points of win rate and +0.06R to +0.12R a trade to a pool that loses −0.23R to −0.27R. No run comes near 60% wins. Trials count is now 248.** The brain scored 584,427 setups with 35 inputs.

### 1a. All 36 streams together

| Run | Trades 2013–2026 | Win % | Avg R after cost | To Jun 2019 | From Jul 2019 | At $0.80 | Verdict |
|---|---|---|---|---|---|---|---|
| 2.0R, no brain (every setup) | 93,996 | 33.4% | -0.228 | -0.280 | -0.176 | -0.437 | reference |
| 2.0R, brain keeps its top 30% | 44,571 | 34.7% | -0.173 | -0.232 | -0.112 | -0.350 | fail |
| 2.0R, brain keeps its top 10% | 15,676 | 36.1% | -0.113 | -0.150 | -0.072 | -0.238 | fail |
| 2.0R, brain trained on shuffled labels (top 30%) | 39,444 | 33.3% | -0.222 | -0.274 | -0.172 | -0.420 | reference |
| 1.0R, no brain (every setup) | 119,406 | 46.9% | -0.274 | -0.338 | -0.212 | -0.489 | reference |
| 1.0R, brain keeps its top 30% | 48,891 | 48.8% | -0.194 | -0.240 | -0.150 | -0.365 | fail |
| 1.0R, brain keeps its top 10% | 18,707 | 48.9% | -0.161 | -0.205 | -0.115 | -0.300 | fail |
| 1.0R, brain trained on shuffled labels (top 30%) | 49,193 | 47.1% | -0.261 | -0.308 | -0.209 | -0.467 | reference |

What the brain chose (2R, top 10%): 53% of its trades are on 15- and 30-minute charts against 72% with no brain. It moves toward slower charts, where cost hurts less, but still takes most trades on the fast ones.

### 1b. The brain on the one profitable stream (fresh_v long 12h)

| Run | Trades 2013–2026 | Win % | Avg R after cost | To Jun 2019 | From Jul 2019 | At $0.80 | Verdict |
|---|---|---|---|---|---|---|---|
| 2R, no brain | 460 | 38.0% | +0.092 | -0.046 | +0.226 | +0.061 | reference |
| 2R, brain keeps its top 30% | 352 | 38.1% | +0.102 | -0.003 | +0.199 | +0.072 | fail |
| 1R, no brain | 602 | 51.0% | -0.011 | -0.101 | +0.082 | -0.042 | reference |
| 1R, brain keeps its top 30% | 443 | 51.9% | +0.008 | -0.039 | +0.060 | -0.023 | fail |

### 1c. What the numbers say
1. **Session, rates, dollar, VIX, war-risk and the news calendar do carry information**, and the model finds it out of sample: every brain run beats both the no-brain pool and the shuffled-label brain in both halves.
2. **The information is worth about a tenth of an R per trade.** The pool starts a quarter of an R under water, mostly from cost on fast charts, so the result stays negative: −0.11R at best.
3. **Win rate barely moves**: 33.4% → 36.1% at 2R and 46.9% → 48.9% at 1R. 60% is not in sight.
4. **On the 12-hour stream the brain changes almost nothing** (38.0% → 38.1% wins, +0.092R → +0.102R at 2R, fewer trades, less total profit).
5. **A caution about the live sleeve that this test exposed:** on 2013–June 2019 alone the 12-hour stream is slightly negative (−0.046R); its profit comes from 2009–2012 and from July 2019 on (+0.226R). A376's first half (2009–2017) hid that because it included the 2009–2012 run. The sleeve still passes A376's own rule, but it can have flat stretches of several years.

### 1d. Limits
- As stated in section 0: the dollar and geopolitical indexes arrive late in real life, so a live brain would do a little worse than this test; the news file covers US jobs, CPI and FOMC only; VIX stands in for sentiment.
- Default model settings, no tuning, to keep the trial count honest.

Run again: `cd 07-trading && python3 research/quant_brain.py /path/xauusd_M1.parquet` and the same with `stream` (about 4 minutes each). Numbers: `reports/quant-brain-2026-12-05.json`. Research only, not investment advice.
