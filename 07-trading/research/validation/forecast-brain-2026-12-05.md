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
