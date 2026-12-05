# A408: our own forecasting brain on the lower timeframes, reading volume and events

Akhil, 5 Dec 2026: "how that model is reading 4 candles ahead do the same technique for lower time frame ... append to our brain ... every event every volume spike ... brain needs to take more trades".

**How the public model (A407) forecasts**: it was trained on a very large number of unrelated time series to continue a line of numbers. It is given the last 256 closes and returns a range for the next bars. On gold that range sat almost exactly on the last price, which is why its direction was a coin flip (50.7%). It never saw volume, the clock or the news calendar. There is no technique in it to copy; what can be done is to train a forecaster of our own on gold with those inputs. That is this item.

## 0. Rules, written before any result (trials 396 to 398)

**Data**: the demo broker's own 5-minute gold bars with tick volume (MetaQuotes-Demo export), 2009 to 4 Dec 2026, server time. Events: the 637-event high-impact US file plus ISM/ADP by rule (as the EA's news gate).

**Three forecasters, one per timeframe**: M5, M15 and H1, each forecasting whether the close 4 bars ahead is above the current close.

**22 inputs, all known when the bar closes**: moves over the last 1, 2, 4, 8, 16 and 48 bars in ATR; bar range and body; position in the 50-bar range; distance from the 20- and 50-bar averages; volatility now against its 100-bar average; **volume**: this bar against its 96-bar average, the largest such reading in the last 8 bars, how many of the last 8 bars were spikes (over 3 x average), share of the last 8 bars' volume that came on up bars, recent volume trend; **events**: minutes since the last high-impact event and minutes to the next (both capped at one day); hour and weekday; the H4 trend state.

**Model**: gradient-boosted trees (100 trees, 31 leaves, at least 200 bars a leaf), the kind that exports to MQL5 as in A394. Walk-forward: each year is forecast by a model trained on the five years before it. First forecast year 2014.

**Control**: the same with the training answers shuffled.

**Test 1, forecast**: share of forecasts with the right direction, against "always up" and the control; all years, both halves, last two years; and the same for the model's most confident 10%.

**Test 2, trade**: when the model's confidence is above the 90th percentile of all its earlier forecasts: enter in its direction at the next bar's open, stop 2 x ATR(20), exit after 4 bars. Spread $0.20, gates on (so nothing is entered within two hours of a high-impact event), stops under $1.50 skipped, one trade at a time. Pass rule as A401: 200+ trades; average R above zero in both halves (to 2017, from 2018), over the last two years and with the spread doubled; and the control must not pass.

**Test 3, more money**: a passing forecaster joins the v3 benchmark and must meet the A406 rule (more R a year and no fewer than 179 of 186 E8 passes at 0.50% risk).

Stops are checked on 5-minute bars here (stop first inside a bar), because the broker's volume data is 5-minute. Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `98c2402`)

**Short answer: this is the first brain in the project that beats its control at forecasting. On 900,994 five-minute forecasts it is right 52.1% of the time (control 50.0%), and 56.8% on its most confident tenth (control 50.5%). It still loses when traded: -0.047R a trade on M5, -0.024R on M15, -0.004R on H1. The moves it can foresee 4 bars ahead are smaller than the $0.20 spread plus the noise around them. And the skill is fading: 53.1% before 2018, 51.7% since, 51.0% in the last two years.**

### 1a. Test 1: direction 4 bars ahead, out of sample, 2014–4 Dec 2026

| Timeframe | Forecasts | Model right | Control right | "Always up" right | First / second half | Last two years: model vs always up | Most confident 10% |
|---|---|---|---|---|---|---|---|
| 5min | 900,994 | 52.1% | 50.0% | 50.4% | 53.1% / 51.7% | 51.0% vs 50.9% | 56.8% (control 50.5%) |
| 15min | 302,574 | 52.0% | 50.1% | 50.7% | 53.0% / 51.5% | 50.8% vs 51.2% | 57.2% (control 50.6%) |
| 1h | 75,830 | 51.4% | 50.5% | 51.0% | 51.9% / 51.3% | 51.6% vs 52.0% | 55.0% (control 51.4%) |

### 1b. Test 2: traded on its most confident forecasts

| Run | Trades | A week | Win % | Avg R | To 2017 | From 2018 | Last two years | Spread $0.40 | Rule |
|---|---|---|---|---|---|---|---|---|---|
| 5min model | 13,002 | 19.3 | 49.6% | -0.047 | -0.064 | -0.038 | -0.035 | -0.131 | fail |
| 5min control | 31,036 | 46.1 | 44.5% | -0.068 | -0.108 | -0.057 | -0.026 | -0.134 | fail |
| 15min model | 8,207 | 12.2 | 50.3% | -0.024 | -0.028 | -0.022 | -0.034 | -0.086 | fail |
| 15min control | 16,977 | 25.2 | 44.9% | -0.060 | -0.097 | -0.051 | -0.031 | -0.110 | fail |
| 1h model | 2,597 | 3.9 | 50.3% | -0.004 | -0.015 | +0.003 | +0.011 | -0.032 | fail |
| 1h control | 4,205 | 6.2 | 47.8% | -0.029 | -0.069 | -0.020 | -0.040 | -0.053 | fail |

- The model beats its control on every timeframe (M5 -0.047R against -0.068R; M15 -0.024R against -0.060R; H1 -0.004R against -0.029R), so the skill is real. It is not big enough to pay the spread.
- H1 is the closest: break-even before doubling the spread, +0.011R in the last two years. It fails on the first half and on doubled spread.

### 1c. What the brain is reading (M15, accuracy lost when one group of inputs is scrambled)

| Test year (trained on the 5 years before) | Accuracy | Price moves (12 inputs) | Volume (5) | Events (2) | Clock (2) | H4 trend (1) |
|---|---|---|---|---|---|---|
| 2019 | 51.7% | +1.9 pts | +0.6 pts | +0.1 pts | +0.1 pts | -0.1 pts |
| 2022 | 51.4% | +1.3 pts | +0.1 pts | +0.1 pts | +0.3 pts | +0.1 pts |
| 2025 | 51.4% | +0.9 pts | -0.1 pts | -0.4 pts | +0.1 pts | +0.0 pts |

- Almost all of the skill comes from the recent price moves: after a sharp short move the next few bars tend to give a little back. Volume added half a point in 2019 and nothing by 2025. Event timing, the clock and the H4 trend add nothing measurable. (Entries within two hours of an event are blocked by the gate anyway.)
- A give-back of that size on bid closes is partly the bid bouncing inside the spread, which cannot be collected by someone who pays the spread. That fits the trading result.

### 1d. Test 3: not run
No forecaster passed Test 2, so nothing joins the benchmark. Brain v3 (12h buy + H4 trend) stays as it is.

### 1e. What is worth trying next, and what is not
- Worth one test: train the same forecaster on a target that already includes the cost ("will price move more than the spread plus 0.5 ATR in my direction before it moves that far against me") instead of plain direction. That asks for moves large enough to trade. It is a new trial family and needs its own rules first.
- Not worth it: more inputs of the same kind, a bigger model, or more trades from this forecaster. 20 trades a week at -0.047R is a faster loss, not more profit.
- Trials to date: 398.

Run again: `cd 07-trading && python3 research/forecast_brain.py /tmp/mq/5m` (about 3 minutes). Research only, not investment advice.
