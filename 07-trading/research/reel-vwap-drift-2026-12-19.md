# Reel: "Drift VWAP Pullback" (Matteo Conti) ported to gold, 19 Dec 2026

Akhil's reel (Kishan Chawla, Facebook, 18 Dec 2026) points to the IQCapital video "Ex-Market Maker Shows the Exact VWAP Setup
That Gets Traders Funded". Akhil said "Yes" to porting it to gold and testing it against the E8 Pro rules.
Research only, not investment advice. **The demo gold bot is not changed by this note.**

## Source rules (NQ futures, from three summaries of the video: youtubesummary.com, sozai.app transcript, gist.ly)
VWAP on the 15-minute chart anchored 9:30 ET, applied to 5-minute bars. Long when price > VWAP, VWAP rising over the last
15 minutes and NQ up >= 0.1% over the last hour (short = mirror). Enter on the first counter-colour 5-minute candle, at the next
open. Stop 80 pts, target 40 pts (long) / 50 pts (short). No trades 9:30-10:30 ET, none after 15:30, flat by 15:55. One position,
max 4 trades and max 2 losses a day. Claimed: 49.8% pass per prop attempt, 93.6% to pass at least one of four.

## Gold port (written 19 Dec 2026 before any result; trials T0056-T0058)
- Data: OANDA XAU_USD 1-minute, 2009-01 to 2026-12-11 (HF bunqi/OANDA_XAUUSD_Gold), OANDA tick volume as VWAP weight.
- Times: same New York clock (the US session is gold's busiest). VWAP = tick-weighted typical price from 9:30 ET, value taken
  at the last completed 15-minute bar. Trend checked at each 5-minute close using that 15-minute VWAP:
  long = close > VWAP, VWAP above its value 15 min earlier, close >= 0.1% above the close 60 min earlier. Short = mirror.
- Entry: first red 5-minute candle (long) / green (short) while the trend holds, from 10:30 ET; fill at the next 1-minute open.
- Stop and target scaled to price (NQ 80/40/50 pts on ~20,000 = 0.40% / 0.20% / 0.25%): stop 0.40% of entry,
  target 0.20% (long) / 0.25% (short). Stop checked first inside a minute. Flat at 15:55 ET. Same day limits as the source.
- Costs: spread $0.20 a trade (house convention); doubled $0.40 for the stress check.
- **Step 1, alone (A401):** at least 200 trades; average R above zero before 2018, after 2018, since 19 Dec 2024 and at
  doubled spread. A fail ends the test (no tuning, no other stop/target tried).
- **Step 2, E8 Pro $10K money test** (rules read 19 Dec 2026 on e8markets.com/e8-pro, confirmed by propfirmmatch.com and tradetanto.com:
  8% target, 2.5% daily loss, 8% static max loss, no time limit). Risk per trade 0.25% (T0056), 0.5% (T0057), 1.0% (T0058).
  (a) Real path: a new attempt starts every Monday from 2024-01-01; pass = +8% before -8% or a day at -2.5%.
  (b) 20,000 Monte Carlo attempts drawing whole trading days (with replacement) from 2018-on days.
  Daily loss is on closed trades; one position at a time, so floating loss never exceeds one stop.
  Compare with the video's 49.8% per attempt.

## Results
(filled in after the run, below this line; the rules above are not edited)

**Fails step 1 (A401). The reel's strategy loses money on gold after costs, so it does not go near the bot.**
Run 19 Dec 2026, `python3 research/reel_vwap_drift.py <OANDA M1> reports/reel-vwap-drift-2026-12-19.json` (25 s).
Implementation detail: "first red candle" = a red 5-minute bar whose previous bar was not red (start of a pullback).

| Trades | Win | Avg R | Before 2018 | After 2018 | Since 19 Dec 2024 | Doubled spread | Buys / sells | A401 |
|---|---|---|---|---|---|---|---|---|
| 10,115 | 56.0% | −0.029 | −0.048 | −0.008 | −0.024 | −0.061 | 5,383 / 4,732 | **fail** |

Only 4 of 18 years are above zero (2016, 2019, 2022, 2023), all under +0.02R. A 56% win rate is not enough when the
target is half the stop: a long needs about 67% to break even before costs.

Step 2 was run only for the record (a step-1 fail already ends the test). E8 Pro $10K, pass = +8% before −8% or a −2.5% day:

| Risk a trade | Real path, attempt every Monday from 2024 | Monte Carlo pass, 20,000 attempts | Median days to pass | Pass ≥1 of 4 |
|---|---|---|---|---|
| 0.25% | 0 of 152 | 15.1% | 664 | 47.9% |
| 0.5% | 0 of 152 | 33.3% | 253 | 80.2% |
| 1.0% | 27 of 152 (17.8%) | 41.5% | 66 | 88.3% |

**Lesson:** a losing strategy can still "pass" a prop challenge by luck: at 1% risk this one passes 41.5% of simulated attempts
and 88% "at least one of four", close to the video's 93.6%. The four-attempt figure measures luck plus the fee you pay,
not an edge; a funded account run on a negative-R strategy then gives the money back. Judge by step 1 (average R after
costs across eras), then the money test. Our demo bot v1.x stays as it is (edge +0.187R over 21 years, handoff 4 Dec).
