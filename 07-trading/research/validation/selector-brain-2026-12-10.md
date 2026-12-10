# A469 Selector brain: one ML that scores every signal from every strategy and takes only the good ones (Akhil 10 Dec 19:28)

Research only, not investment advice.

## 0. What Akhil asked, and what is new

"Brain and ML combined ... based on the time frame and news and all other indicators ... pick the best winning strategy and trade entry and exit ... that's why I am giving more ideas, strategies and reels to enhance the brain's assessment." Until now the ML judged only four lower-timeframe members, and reel strategies were kept or dropped whole. New here: **one model sees every candidate signal from all 21 strategies** (the bot's own, plus every reel/friend strategy tested since 8 Dec, including the ones that failed on their own), with its timeframe, session, hour, news distance, trend, volatility and recent results, and predicts the expected R of that single trade. A failed strategy can still contribute its good moments if the model can tell them apart.

## 1. Rules (pushed before any result; trials 615-617; count was 614)

- Candidates 2009-2026: v1.0.1 session brain + Williams, Donchian H1/M30, 15-min and 5-min entries, volume profile (596), EMT, strong order blocks, friend F1, and the failed ones: VWAP fade (598), VWAP breakout fail, Initial Balance fade and breakout, candle group, 3-candle, Tradefather, Fibonacci OTE, Asia EQ, valid FVG.
- Inputs: the 23 A426 inputs (strategy id as a category; the two track-record inputs computed over this candidate list).
- Model: average of a LightGBM regressor and an ExtraTrees regressor (400 trees, min leaf 50) on R clipped to [-1.5, 6]; walk-forward by calendar year, trained only on trades closed before 1 Jan of the test year (first test year 2012). Three shuffled-label controls.
- Skill check (reported): real average R of out-of-sample trades with predicted R >= 0 vs < 0, against the controls.
- Trials, each then with "one lower-timeframe trade at a time":
  - **Q1 (615):** the v1.2 strategies only (no old gate), keep a trade when predicted R >= 0.
  - **Q2 (616):** all 21 strategies, keep a trade when predicted R >= 0.
  - **Q3 (617):** all 21 strategies, keep when predicted R >= 0.10.
- Money test: five firms, $10K at 0.30%, starts 2012-2023, against v1.2 (brain + I1 gate + volume profile + EMT + strong order blocks). Pass per firm: mean paid higher, no more lost accounts, and mean paid not lower in either half of the start dates. Pick = the trial passing on the most firms (tie: FTMO 1-Step mean paid). No pass = v1.2/v1.3 stays the product.
- A pass is a research result; shipping it needs the regressor and the extra strategies inside the EA with parity tests, then the demo.

## 2. Result (run 10 Dec 2026; rules pushed first in `a426a97`)

**Fails on all five firms, all three trials. v1.2/v1.3 stays the product.** 31,807 candidate signals from 22 strategies (the plan said 21: Williams was miscounted); 27,022 scored out of sample (2012-2026).

Skill: signals the model would take averaged **+0.069R** (8,099), the ones it would skip **-0.015R** (18,923). Shuffled-label controls "took" -0.022R, +0.035R and **+0.086R**: one control beat the real model, so this separation is not clearly beyond luck.

By strategy (all scored signals -> kept ones): helped Donchian H4 0.340 -> 0.426, H1 0.106 -> 0.184, M30 0.084 -> 0.156, friend 0.100 -> 0.245, valid FVG 0.067 -> 0.197, volume profile 0.046 -> 0.098, 3-candle -0.067 -> +0.034. Did **not** rescue the failed ones: EMT -0.081 -> -0.127, Tradefather -0.055 -> 0.000, VWAP fades and IB still negative, Asia EQ -0.166 -> -0.207. It nearly switched off the 5-min/15-min entries (104 of 2,679 kept, at -0.174R): their profit comes from rare 10R wins, which a per-trade score cannot see coming.

Money test ($10K, 0.30%, starts 2012-2023; mean paid, lost):

| Firm | v1.2 | Q1 own strategies | Q2 all, pred >= 0 | Q3 all, pred >= 0.10 |
|---|---|---|---|---|
| FTMO 1-Step | $1,284, 0 | $1,029, 0 | $952, 34 | $1,027, 0 |
| The5ers High Stakes | $839, 0 | $650, 0 | $764, 6 | $623, 0 |
| FTMO 2-Step | $724, 0 | $531, 0 | $690, 1 | $533, 0 |
| The5ers Hyper Growth | $620, 12 | $531, 2 | $459, 21 | $565, 15 |
| E8 Pro | $228, 1 | $209, 0 | $166, 13 | $216, 1 |

Read: a single model choosing among everything pays 15-30% less than the current design (hand-tested strategies + the narrow ML gate where the ML has shown skill). With about 30,000 past signals and a weak signal-to-noise ratio, there is not enough information to pick trades more finely than that. Trials now 617.
