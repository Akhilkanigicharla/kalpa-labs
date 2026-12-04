# A364: Akhil's "probe scalp" and "session scalp" ideas, tested (4 Dec 2026)

Akhil (4 Dec 2026): after an H1 setup, run 2–4 small 1-min or 5-min scalps; if they win, the main trade is
likely to hit target (keep it, aim bigger); if they lose, close the main trade early. Also: before the Asian,
London and New York sessions, take quick scalps to read the day's direction.

## 0. Pass rules (written before any result was seen)

Data: bot trades = the 21-year harness (`btc_test.trades`, same weights and cost as A362), replayed minute by
minute on HistData M1 (Hugging Face `vichetkao/xauusd_dataset_2026`, `bars_reference/xauusd_M1.parquet`,
UTC, 2009-03 to 2026-01). Broker server time is converted to UTC (EET, EU daylight saving).
Cost: $0.40/oz round trip on every trade, probes included; stress at 2x.
Halves: H1 = trades entered 2009–2017, H2 = 2018–2026.

### Test A: probe confirmation (keep / cut / add)
Baseline = the same bot trades replayed on M1 with their own stop and target (no probes).
Probes run back to back from the entry minute, same direction, target = stop = a fraction of the main stop.
- A1: 3 probes on M1, each ±0.15R. 2 or more probe losses → close the main trade at that minute.
- A2: 3 probes on M5 closes, each ±0.25R. Same cut rule.
- A3: A2, and the probes are real trades at 0.25x main risk (their own result and cost counted).
- A4: A2, and when 2 or more probes win, add a second position at 0.5x risk with the main trade's stop and target.
- A5: A2 cut rule + A4 add rule together.
PASS for a variant: average R per trade higher than baseline by at least +0.02R in BOTH halves, worst
drawdown (in R) no more than 10% worse than baseline, and still above baseline at 2x cost.

### Test B: session scalps (stand-alone, M5)
- B1: Asian range = 00:00–07:00 UTC high/low. First M5 close outside it between 07:00 and 10:00 UTC → trade
  the break, stop at range middle, target 1R. One trade a day.
- B2: B1 with target 2R.
- B3: New York opening range = 13:30–14:00 UTC. First M5 close outside it before 16:00 → break trade,
  stop at the other side, target 1R.
- B4: B3 fade (trade back into the range), target = range middle, stop 1x range beyond.
- B5: Asian-session scalp: 00:00–03:00 UTC range, break between 03:00 and 06:00, target 1R.
Stop capped at $15 (skip the day if wider) and floored at $1.50 (the bot's minimum stop).
PASS for a variant: at least 300 trades, average R ≥ +0.05 after cost in BOTH halves, and above 0 at 2x cost.

### Test C: "only take the trades that win" (walk-forward gradient boosting filter)
Features known at entry only (hour, weekday, strategy, side, stop size in ATR, H1 returns 1/6/24 h, ATR ratio,
distance to 20/50/200 EMA in ATR). Train on all earlier years, predict the next year (2012 onward), skip
trades with predicted win chance in the lowest third.
PASS: average R of kept trades higher than all trades by at least +0.03R in 10 of the 14 test years, and total
R not lower than the unfiltered bot.

Trials so far for the deflated Sharpe count: 58 (A363) + 11 here = 69.
Nothing that fails here goes into the live EA.

## 1. Results (run 4 Dec 2026, after section 0 was committed to this file)

Data check: H1 entry prices match the M1 prices at the converted UTC minute (median gap $0.05).

### Test A: probe confirmation, 20,679 bot trades, 2009-03 to 2025-09 (`reports/probe-confirm-2026-12-04.json`)
| Variant | Avg R/trade | 2009–17 | 2018–26 | Weighted R total | Pass |
|---|---|---|---|---|---|
| Baseline (bot as is) | **+0.172** | +0.169 | +0.175 | +3,133 | — |
| A1 M1 probes, cut | −0.122 | −0.125 | −0.118 | −1,998 | no |
| A2 M5 probes, cut | −0.166 | −0.160 | −0.172 | −2,624 | no |
| A3 real probes | −0.467 | −0.463 | −0.471 | −7,822 | no |
| A4 add on 2 probe wins | +0.202 | +0.194 | +0.211 | +3,686 | passed the rule, **failed the re-check** |
| A5 cut + add | −0.136 | −0.136 | −0.137 | −2,071 | no |

A4 re-check (`reports/probe-add-robust-2026-12-04.json`): A4 priced the added position from the main trade's R,
which depends on a rebuilt stop size. Simulating the added position minute by minute on M1 instead: 6,822 adds,
48.5% win, −0.013R each, −47 weighted R over 17 years, 8 of 17 years positive. A4 is rejected.

Why cutting fails: the bot wins on payoff (avg win about +1.9R, avg loss about −1.1R, 42% wins). Two small probe
losses happen in roughly half of all trades, winners included; cutting them turns a −1R/+2R bet into many
−0.3R exits. Probes carry no information about the main trade's outcome.

### Test B: session scalps, M5, 2009–2026 (`reports/session-scalps-2026-12-04.json`)
| Variant | Trades | Win % | Avg R after cost | 2009–17 | 2018–26 | Pass |
|---|---|---|---|---|---|---|
| B1 Asian range break at London, 1R | 2,898 | 49.3 | −0.127 | −0.122 | −0.133 | no |
| B2 same, 2R | 2,898 | 35.0 | −0.129 | −0.125 | −0.133 | no |
| B3 NY opening range break, 1R | 3,714 | 48.5 | −0.075 | −0.087 | −0.060 | no |
| B4 NY opening range fade | 3,813 | 56.6 | −0.105 | −0.104 | −0.106 | no |
| B5 Asian scalp 03–06 UTC | 2,648 | 52.7 | −0.102 | −0.098 | −0.106 | no |
Before cost these are close to zero; the $0.40/oz cost on small stops (about 0.1R) makes every one a loser.

### Test C: walk-forward gradient-boosting filter (`reports/ml-filter-2026-12-04.json`)
Better by +0.03R in 9 of 14 years (needed 10). Kept trades total 2,166R against 2,732R for all trades, and the
win rate only moved from 41.4% to 42.3%. Fails: the model cannot tell winners from losers in advance (same as A362).

## 2. Verdict
All 11 variants fail. The live EA stays unchanged. Trials for the deflated Sharpe count: 69.
