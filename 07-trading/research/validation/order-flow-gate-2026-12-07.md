# A444 Order flow inside the ML gate (Akhil 7 Dec 21:13: "enhance brain with ml to see and validate the trades using order flow")

## 0. Rules (pushed before this run)

Why this is a new test, not a repeat: A436 added order flow to the ML grade of the session trades (v1.0.1 + Williams) and it added nothing. A442 then showed the ML earns its keep only as a gate on the lower-timeframe trades (M5/M15/M30/H1). This trial asks the one open question: does order flow help the ML judge those lower-timeframe trades?

- Trades: the four lower-timeframe strategies from `all-timeframes-brain-trades-2009-2026.csv`, entered 1 Jul 2021 to 22 May 2026 (tick data range).
- Inputs: the 23 A426 inputs (FEATS_A) without, and with the four A436 order-flow inputs (side-signed tick delta 60 and 15 min, quote imbalance 60 min, activity vs 20-day median), all from minutes strictly before entry.
- Model: A429 ensemble, walk-forward by year, MIN_TRAIN 250 (as A436). Five shuffled-label controls.
- Trial 595. Pass: within-strategy AUC with order flow - without >= 0.020, and with > every control.
- Only a pass earns a money test (A442 I1 gate, starts from the first test year) and an EA change. A fail means the order-flow inputs stay out of the bot.
- Known limits as A436: spot-gold "volume" is dealer quote size, not trades; one data feed.

## 1. Result (run 7 Dec 2026, `research/order_flow_gate.py`, `reports/order-flow-gate-2026-12-07.json`)

**Fails. Order flow makes the ML worse at judging lower-timeframe trades: within-strategy AUC 0.5633 without, 0.5476 with (-0.016; needed +0.020).** Controls 0.453-0.537.

- 2,614 lower-timeframe trades, Jul 2021 - May 2026, first test year 2023.
- The ML without order flow still sees real skill on these trades (0.563 vs controls at most 0.537), which agrees with A442.
- Read: the four proxies add noise; the model spends splits on them. Same answer as A436 for the session trades.
- The bot keeps the A442 gate without order-flow inputs (A443). Trials now 595.
