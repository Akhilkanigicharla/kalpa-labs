# A557 Gold "human quant brain": forecast setups ahead, confirm on every timeframe, scale in, quick wins + runners, daily research loop (23 Dec 2026)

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
half keeps the trade's exit); s scale-in on confirmation (td_score >= 3 from A552 and forecast probability > 0.55:
add 0.5x as a quick-win trade, most risk on one idea 1.5x); qs both; g forecast gate (skip when the trade's direction
has probability < 0.40); m the same gate with gold's macro drivers (US dollar index, 10-year real yield from FRED,
used from the day after publication; CPI/jobs/FOMC timing already in the inputs). Fixed $10K, 0.30% risk, 2% open-risk
cap, $150 day stop, double costs, 2017 to Dec 2026 out of sample. Win rule: more profit, worst drop not bigger, better in
2 of 3 blocks, luck test (20 random versions of the same size; at most 4 reach its profit). Reported for each: share
of green days, worst day, daily Sharpe, because the aim is steady daily profit.

## 3b. Robustness of the forecast gate (A557b), written after section 4's first result and before its own run

The forecast gate (g) was the one version that passed. research/quant_brain_robust.py checks, without picking anything
new (the candidate stays g at 0.40): neighbouring cut-offs 0.35 / 0.45 / 0.50, three more model seeds, monthly refits,
five label-shuffle twins (a real signal should beat a model trained on shuffled outcomes), and year by year, last 12
months, green days, worst day and daily Sharpe against v1.9.

## 4. Results (brain: run 51280320927 job "brain"; verify_ml.py PASS. Forecast benchmark: see 4c)

### 4a. The brain designs against v1.9 (2017 to Dec 2026, all out of sample, fixed $10K, double costs)

| Version | Trades | Win | Profit (2x cost) | PF (2x cost) | Worst drop | 2017-20 | 2021-24 | 2025-Dec 26 | Random versions at least as good |
|---|---|---|---|---|---|---|---|---|---|
| a v1.9 (demo now) | 11,712 | 24.9% | $9,498 | 1.12 | $2,987 | $1,918 | $3,358 | $4,223 | - |
| q quick win + runner | 19,654 legs | 36.8% | $1,783 | 1.03 | $2,621 | $216 | -$1,188 | $2,755 | - |
| s scale-in on confirmation | 13,007 | 27.1% | $9,105 | 1.11 | $3,112 | $1,981 | $2,826 | $4,298 | 12/20 |
| qs both | 20,941 legs | 37.4% | $1,347 | 1.02 | $2,890 | $180 | -$1,639 | $2,806 | 12/20 |
| **g forecast gate** | 10,989 | 25.0% | **$10,109** | 1.14 | **$2,723** | $2,645 | $3,579 | $3,885 | 2/20 |
| m forecast gate + macro | 9,843 | 25.1% | $11,144 | 1.17 | $3,054 | $1,082 | $5,214 | $4,848 | 0/20 |

- **Quick win + runner loses most of the money.** v1.9 wins only 1 trade in 4; its profit comes from the few trades
  that run far. Taking half off at +1R raises the win rate to 37% but cuts exactly those winners, and on a $10K
  account half-size orders often fall under the minimum lot. Quick wins are the wrong tool for this bot.
- **Scale-in on confirmation adds risk, not profit:** random extra entries of the same size do as well 12 times in 20.
- **The forecast gate (g) passes the pre-registered rule:** +$611 and a $264 smaller worst drop, better in 2017-2020
  and 2021-2024, a little worse in 2025-Dec 2026. The forecast does sort v1.9's trades: trades it gave their own direction
  under 40% averaged -0.13 R after double costs (869 trades), 40-45% -0.12 R (1,883), 55-60% +0.43 R (1,831).
- **Adding the dollar and real yields (m)** made more money ($11,144) but a bigger worst drop ($3,054), so it fails.

### 4b. Robustness of g (section 3b's checks; run 51285363458)

| Check | Profit (2x cost) | Worst drop | Last 12 months | Green days | Daily Sharpe |
|---|---|---|---|---|---|
| v1.9 | $9,498 | $2,987 | $3,366 | 38.5% | 0.63 |
| g, seed 0 (the run above) | $10,109 | $2,723 | $2,869 | 38.6% | 0.70 |
| g, seed 1 / 2 / 3 | $9,678 / $9,833 / $9,548 | $2,899 / $2,827 / $2,831 | $2,725 / $2,831 / $3,021 | 38.5% / 38.1% / 38.0% | 0.67 / 0.68 / 0.66 |
| g, monthly refits | $9,835 | $2,792 | $2,749 | 38.2% | 0.68 |
| cut 0.35 / 0.45 / 0.50 | $9,393 / $11,217 / $8,937 | $2,908 / $3,211 / $2,973 | $2,859 / $3,047 / $2,143 | | 0.64 / 0.84 / 0.88 |
| 5 label-shuffle twins | $9,339 to $9,593 (0 of 5 reach $10,109) | $2,977 to $3,175 | | | |

Reading: the gate's effect is real but small. Every seed and the monthly version keep a smaller worst drop than v1.9
and make $50 to $611 more over ten years, while shuffled-label twins look just like v1.9. The size of the gain depends
on the seed (seed 0 was the best of four), and in the last 12 months every version of the gate made $345 to $641 less
than v1.9. Green days do not change (about 38%). So the gate is a modest risk trim, not a money machine.

### 4c. Forecast benchmark (forecast_bench.py, run 51280320927)

Hourly gold, 1 Nov 2025 to 11 Dec 2026, 1,634 forecast points (every 4 hours, 512-hour context), $0.40 an ounce round
trip. A model passes only if its direction hit rate's 95% lower bound is above 50%, its error is below "no change", and
it makes money after costs.

| Model | 1 h hit (low 95%) | 4 h hit | 24 h hit | Error vs no change (24 h) | Best $/oz after costs |
|---|---|---|---|---|---|
| LSTM (small) | 52.7% (50.3%) | 49.6% | 50.1% | 1.001 | -$0.13 |
| Kronos-small (every 8th hour) | 52.5% (49.1%) | 49.6% | 50.3% | 1.960 | +$0.12 (1 h) |
| TimesFM 2.5 200M | 49.9% | 50.7% | 49.6% | 1.037 | +$0.40 (4 h) |
| Chronos-Bolt-small | 50.4% | 50.7% | 49.6% | 1.071 | -$0.63 |
| Chronos-2 | 49.0% | 48.6% | 45.8% | 1.053 | -$0.71 |
| LightGBM (monthly walk-forward) | 47.6% | 49.8% | 50.7% | 1.018 | -$0.08 |
| Momentum / always up | 49.4-50.1% | | | 1.000 | negative |

None passes. The LSTM's 1-hour hit rate is the only one whose lower bound clears 50%, but it loses after costs and its
error equals "no change". So no free model forecasts gold's direction well enough to trade on its own; the forecast is
used only as a filter on v1.9's own trades (A557 g, A561 desk rule), where it passed the walk-forward test.

## 5. Decision and what it means for "profit every day"

- v1.9 stays on the demo. The forecast gate is the only candidate; its gain is thin and it lagged v1.9 over the last
  12 months, so it is put on a forward test first: the daily plan marks every setup the gate would skip, and the demo
  check can compare those against the demo's real trades. It goes to the demo only on Akhil's yes; doing so needs an EA
  input and a small forecast file written on the server (not built yet).
- Daily profit: v1.9 and every version tested here close about 38% of trading days in profit (worst day -$188 on $10K).
  The versions that raised it (the A518 ensemble brain to 40.6%, the A552 skip brain to 42.1%) lost a third to half
  of the profit.
  A bot that wins on most days needs a different kind of edge than any found in this gold data; this is stated plainly
  rather than promised.

## 6. The agent team (daily loop): research/quant_daily.py, .github/workflows/gold-quant-daily.yml

One job per role on free GitHub runners; no Claude, no server, no orders, no secrets. Runs every 6 hours on weekdays
once merged (scheduled runs start from the default branch); on this branch it ran on each push.

| Role | What it does | Tool / model (free) |
|---|---|---|
| Data | OANDA gold minutes (2019 on) + COMEX GC=F hours from Yahoo, moved onto spot by the median gap | pandas, yfinance |
| Market research | US dollar index and 10-year real yield (FRED), CPI / jobs / FOMC dates (events.json, two sources each) | FRED CSV |
| Model picker | forecast_bench.py: every candidate on a clean window; the brain uses a model only if it passes | LightGBM, LSTM, Chronos-Bolt, Chronos-2, TimesFM 2.5, Kronos |
| Regime | trend / range / wild, with v1.9's own wild-gold measure | own code |
| Setup planner | next 7 setups (v1.9's Donchian H4/H1/M30 and prior-day breakouts, last week's high/low, H1 pull-backs, untaken H1 liquidity): trigger, cancel level, chance to reach in 24 h, forecast side, confirmations, and whether the forecast gate would skip it | own code + LightGBM |
| Re-plan / forward test | every plan is kept; after its 24 hours each setup is marked reached / cancelled / not reached and added to a running scorecard (does "reached" match the chances the plan gave?) | own code |
| Risk | account rails unchanged: 0.30% x weight a trade, 2% open risk, $150 day stop, at most 1.5x on one idea | the replay's rails |
| Judge | a change goes to the demo only if it beat v1.9 out of sample at double costs, worst drop not bigger, 2 of 3 blocks, luck test; every proposal logged in proposals.csv | win rule |
| Demo watcher | the existing gold-demo-daily.yml (demo vs replay); its yardstick still needs moving from v1.7 to v1.9 | existing workflow |

Forward test plan: after 20 trading days the scorecard shows whether the planned setups were reached about as often as
the plan said (calibration), and the skipped-by-gate marks can be matched against the demo's own trades.
