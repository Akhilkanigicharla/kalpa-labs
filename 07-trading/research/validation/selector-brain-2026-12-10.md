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
