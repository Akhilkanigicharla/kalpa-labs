# A366: strategy 15, "higher timeframe says buy, wait for the short-timeframe pullback, scalp the turn" + AI context filter (4 Dec 2026)

Akhil (4 Dec 2026, after A365): when the bigger timeframe says buy, the scalping timeframe first moves the
opposite way. Estimate from the longer timeframe where that pullback ends, take the scalp there. Add an "AI mind"
that checks news, volume, fear, wars, the Fed and the dollar before every trade. Use the best books and mentors.

## Research used (ideas only, no code copied)
- Bob Volman, *Forex Price Action Scalping* (2011) and *Understanding Price Action* (2014): with-trend entries
  after a pullback runs out; the second break (second with-trend attempt to end a pullback) beats the first.
- Al Brooks, *Trading Price Action* series: "second entry" (H2 / L2) in a pullback of a trend.
- ICT Optimal Trade Entry: the 61.8–79% retracement of a higher-timeframe impulse leg, with a lower-timeframe
  market structure shift (MSS) as the trigger; target the leg's high (liquidity).
- Context data (all free, fetched 4 Dec 2026): FRED VIXCLS (fear), DTWEXBGS (dollar), DFII10 (real yield),
  DFF (Fed funds), DGS10; Caldara–Iacoviello daily Geopolitical Risk index (wars, threats); 637 scheduled CPI /
  jobs / FOMC events and H1 broker tick volume from HF `vichetkao/xauusd_dataset_2026`. CNN Fear & Greed was
  not reachable from the build cloud (HTTP 418); VIX is used as the fear gauge.

## 0. Pass rules (written before any result)
Same data, costs and exit checks as A365 (M1 2009-03 to 2026-01, $0.40/oz round trip, stress 2x, M1 exits,
stop and target in one minute = stop). Stop floor $1.50, skip if stop > $20.
Bias (closed bars only): long only when H1 close > H1 EMA9 and H4 close > H4 EMA9 at the entry decision
(mirror for shorts).
H1 impulse leg (long): confirmed H1 swing low (3 bars each side), then a later confirmed swing high that is
above the swing high before that low (break of structure), leg ≥ 1.5 H1 ATR. Usable from the close of the
bar that confirms the swing high. OTE zone = 61.8%–79% retracement of the leg. A new leg replaces the old one.
The leg dies if price trades below its low or above its high before an entry.

Variants:
- S15a OTE + M5 MSS: price trades into the zone (the counter move), then an M5 close above the latest confirmed
  M5 swing high (2 bars each side) formed after the leg started → buy next M5 open. Stop = lowest low since
  the zone touch. Target = the leg's high. Skip if target < 1.5x risk. Time stop 24 h. One trade per leg.
- S15b: S15a, entry only in the London (02:00–05:00 NY) or New York (08:30–11:00 NY) killzones.
- S15c Al Brooks H2 on M5: with bias, M5 EMA20 rising over 10 bars; after a 20-bar M5 high, count pullback
  up-legs (bar high above the prior bar's high after a bar that did not); on the 2nd (H2), buy stop 1 cent
  above that bar's high for 3 bars; stop = pullback low; target 2R; time stop 4 h.
- S15d: S15a with the trigger on M1 instead of M5 (M1 swing highs, 2 bars each side).
- S15e: S15a exits: half off at 1R and stop to entry, rest to the leg's high.
- S15f "AI mind": every S15a, S15c and S15d candidate goes through a walk-forward gradient-boosting model
  trained only on earlier years (test years 2012 onward). Inputs at the entry time: minutes to and from the
  nearest high-impact event, VIX level and 5-day change, geopolitical-risk index level and 7-day change
  (previous day's value), dollar index 5-day change, real yield 5-day change, Fed funds 90-day change, H1 tick
  volume ratio, hour, weekday, H1 ATR regime, leg size in ATR, retrace depth, stop in ATR, strategy, side.
  Trades with predicted win chance in the top two-thirds of the training predictions are taken.

PASS (S15a–e): at least 300 trades, average R ≥ +0.05 after cost in BOTH halves (2009–2017, 2018–2026),
average R > 0 at 2x cost, and bot + variant (0.30% each) makes more total R than the bot alone with a worst
drawdown no more than 10% worse.
PASS (S15f): on 2012+ test years only: at least 300 kept trades, kept average R ≥ +0.05 in both 2012–2018 and
2019–2026, > 0 at 2x cost, and the same bot rule.
Trials count: 76 + 6 = 82.

## 1. Results (`reports/scalp15-2026-12-04.json`)
| Variant | Trades | Per month | Win % | Avg R after cost | 2009–17 | 2018–26 | Years positive | Pass |
|---|---|---|---|---|---|---|---|---|
| S15a H1 OTE pullback + M5 structure shift | 473 | 2.4 | 31.7 | −0.197 | −0.330 | −0.046 | 4/17 | no |
| S15b S15a in killzones only | 141 | 0.7 | 29.1 | −0.350 | −0.406 | −0.271 | 3/17 | no |
| S15c Al Brooks H2 on M5 | 16,056 | 79.5 | 35.1 | −0.211 | −0.212 | −0.209 | 0/18 | no |
| S15d S15a with M1 trigger | 1,096 | 5.4 | 25.0 | −0.270 | −0.334 | −0.197 | 2/18 | no |
| S15e S15a, half off at 1R + breakeven | 473 | 2.4 | 48.6 | −0.153 | −0.256 | −0.036 | 4/17 | no |
| S15f AI mind (news, VIX, war risk, dollar, real yield, Fed, tick volume), 2012+ out of sample | 9,850 kept of 14,728 | — | 35.4 | −0.196 (all: −0.206) | −0.213 (2012–18) | −0.178 (2019–26) | — | no |
Before cost the OTE variants are also slightly negative (S15a about −0.07R, S15e about −0.02R). The AI filter
improved the average by only 0.01R. Added to the bot, S15c alone turns the bot's +3,129R into −256R.

## 2. Verdict
All 6 fail. Nothing goes into the EA. Trials count: 82.
