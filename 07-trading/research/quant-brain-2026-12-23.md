# A546 Gold "human quant brain": forecast setups ahead, confirm on every timeframe, scale in, quick wins + runners, daily research loop (23 Dec 2026)

Research only, not investment advice. The demo bot, its server, presets and EA are unchanged by this work. Nothing
touches a real-money account.

## 0. What Akhil asked (23 Dec 2026, IST)

- 13:01: "why you are not enhancing all the best positive winning trades and tweak the strategy and make more money ...
  daily r&d and trade setup according to market before the trend reach there ... ml model based on the history chart
  it will predict next trades like 6 to 7 trades ahead; if the market reaches according to our prediction we will take
  trades to win, if not tweak the rest accordingly".
- 13:05: not only past winners: also "all the technical and fundamental analysis from the best strategy out there and
  prediction with best ml model ... if market reached that setup we confirm all the things and entry more trades in all
  the time frames and take quick wins and other trades will run".
- 13:06: "assign swarm of agents for each task ... pick best ml model and git repo which are pro at their level".
- 13:07: "don't miss anything what all the information I provided you regarding gold, use all of them ... build best
  version which can make money daily".

## 1. Research: tools and models checked (23 Dec 2026; source 1 = GitHub API, source 2 = Hugging Face model card or PyPI/licence file)

| Project | Stars | Licence | Last push | Use here |
|---|---|---|---|---|
| microsoft/qlib | 51,329 | MIT | 9 Dec 2026 | Ideas only (alpha factors, rolling retrain); its data/backtest stack is built for stock cross-sections, not one gold CFD, so its walk-forward loop is mirrored in our own code |
| AI4Finance-Foundation/FinRL | 17,374 | MIT | 15 Dec 2026 | Not used: reinforcement learning on one symbol with ~12k trades a decade overfits; earlier Kalpa RL-style brains lost to v1.8 |
| polakowo/vectorbt | 10,267 | Apache + Commons Clause | 22 Dec 2026 | Not allowed (Commons Clause; see requirements.txt note) |
| nautechsystems/nautilus_trader | 32,621 | LGPL-3.0 | 23 Dec 2026 | Not needed: the live engine is the MT5 EA; our replay matches it (A388/A500) |
| mementum/backtrader | 23,965 | GPL-3.0 | Aug 2024 (stale) | Not used (GPL, unmaintained) |
| kernc/backtesting.py | 9,462 | AGPL-3.0 | Aug 2026 | Not allowed (AGPL) |
| freqtrade/freqtrade | 58,223 | GPL-3.0 | 23 Dec 2026 | Crypto-only; not used |
| TauricResearch/TradingAgents | 127,112 | Apache-2.0 | 22 Dec 2026 | Multi-agent LLM desk; used as the pattern for the agent roles, never as a signal (it has no costed out-of-sample record) |
| amazon-science/chronos-forecasting (Chronos-Bolt-small 47.7M, Chronos-2 119.5M) | 6,609 | Apache-2.0 (HF: apache-2.0) | 22 Dec 2026 | Benchmarked (section 2) |
| google-research/timesfm (TimesFM 2.5 200M) | 36,621 | Apache-2.0 (HF: apache-2.0) | 17 Dec 2026 | Benchmarked |
| shiyu-coder/Kronos (Kronos-small 24.7M, candlestick model) | 50,533 | MIT (HF: mit) | Apr 2026 | Benchmarked (vendored code already in the repo) |
| SalesforceAIResearch/uni2ts (Moirai 2.0) | 1,645 | code Apache-2.0, **weights CC BY-NC 4.0** (HF) | Jun 2026 | Left out: weights are non-commercial |
| dmlc/xgboost, LightGBM | 29,142 / - | Apache-2.0 / MIT | 23 Dec 2026 | LightGBM benchmarked and used (already in the lab) |
| Nixtla neuralforecast / statsforecast, unit8co/darts | 4,363 / 5,039 / 9,634 | Apache-2.0 | Dec 2026 | Not needed: the small LSTM below covers the deep-learning check without a new framework |

Evidence that matters before building: Kalpa's own earlier tests already found Chronos-Bolt direction 50.7% (H4) /
50.4% (H1) and a loss when traded (A407), Chronos-2 +0.007 AUC as a gate input (A426), and Kronos probabilities worse
than a coin flip on four index markets (A250). Published benchmarks of these models (Chronos and TimesFM papers, GIFT-Eval)
are on general series, not on beating a market after costs. So the benchmark below is the test that decides.

## 2. Forecast benchmark rules (fixed before the run): research/forecast_bench.py

Data: OANDA gold 1-minute to 11 Dec 2026, hourly closes. Clean window: forecasts from 1 Nov 2025 on (after every
foundation model's release, so none has seen these prices). Every 4th hour, from the last 512 closed hours; horizons
1, 4 and 24 hours. Models: random walk, momentum, always-up, LightGBM (monthly walk-forward), small LSTM (trained to Oct
2025), Chronos-Bolt-small, Chronos-2, TimesFM 2.5, Kronos-small. Pass bar: hit rate's 95% interval above 50%, error
below the random walk's, positive at double costs ($0.40 a round trip per ounce). The brain uses a model's forecast
only if it passes; otherwise the brain's forecast is the walk-forward LightGBM (section 3) and the report says plainly
that prediction adds no proven edge.

## 3. Brain rules (fixed before the run): research/quant_brain_v2.py, trials T0083-T0088

v1.9's 10 setups decide where a trade can start. On top, each pre-declared: q quick win + runner (half takes +1R,
half keeps the trade's exit); s scale-in on confirmation (td_score >= 3 from A545 and forecast probability > 0.55:
add 0.5x as a quick-win trade, most risk on one idea 1.5x); qs both; g forecast gate (skip when the trade's direction
has probability < 0.40); m the same gate with gold's macro drivers (US dollar index, 10-year real yield from FRED,
used from the day after publication; CPI/jobs/FOMC timing already in the inputs). Fixed $10K, 0.30% risk, 2% open-risk
cap, $150 day stop, double costs, 2017 to Dec 2026 out of sample. Win rule: more profit, worst drop not bigger, better in
2 of 3 blocks, luck test (20 random versions of the same size; at most 4 reach its profit). Reported for each: share
of green days, worst day, daily Sharpe, because the aim is steady daily profit.

## 4. Results

(filled in from the runs)

## 5. Robustness of the forecast gate (A546b), written after section 4's first result and before its own run

The forecast gate (g) was the one version that passed. research/quant_brain_robust.py checks, without picking anything
new (the candidate stays g at 0.40): neighbouring cut-offs 0.35 / 0.45 / 0.50, three more model seeds, monthly refits,
five label-shuffle twins (a real signal should beat a model trained on shuffled outcomes), and year by year, last 12
months, green days, worst day and daily Sharpe against v1.9.
