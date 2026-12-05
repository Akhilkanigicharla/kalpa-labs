# A383: latest-week trade list and a 2026 forward check on MetaQuotes-Demo data (5 Dec 2026)

Akhil (5 Dec 2026): "give me back results for the last one week, how many trades it takes and everything, entry and
exit, so that I compare with the live bot."

## 0. What is run, fixed before any result
New data: Hugging Face `bnq-ii/MT5_MetaQuotes-Demo_XAUUSD` (bars exported from the MetaQuotes-Demo server, the
same server as Akhil's demo; no licence stated, used for analysis only, not redistributed). Checked first against
our own file on the 8 days they share (2–9 Jan 2026): same clock (UTC), 1-minute changes correlate 0.997, mean
price gap $0.29. Its 1-minute bars stop on 4 Nov and start again on 1 Dec; the gap is filled with the same
server's 5-minute bars (fine for every timeframe of 15 minutes and up). Data ends Fri 4 Dec 2026 15:49 UTC.
Everything our tests used ended on 9 Jan 2026, so 10 Jan–4 Dec 2026 is data no rule or model here has seen.
Frozen settings, nothing tuned on the new data:
- Old live mix (what the demo server runs unless the rebuilt zip was installed): the seven limit-order streams of
  `rebuild.LIVE_W` (fresh_v long 1h/2h/4h, fresh_v short 2h, qm long 1h/4h, qm short 1h), 2R target, with the
  live clock rules (`ea_order.run_live`). The eighth, the scored EA+MSNR 1h engine, is listed only if its
  simulator returns prices; its simulator failed the no-edge check in A376 (too harsh).
- Rebuilt bot: fresh_v long 12h, 2R target, same clock rules.
- Brain v2 (A382, 1R target, best 10%): the 2026 model is trained on trades that ended before 1 Jan 2026.
  Its silver/currency inputs end in March 2025 and are empty in 2026, so it runs on 50 of its 56 inputs.
Output: (a) every trade of the week Mon 30 Nov–Fri 4 Dec 2026 with entry, stop, target, exit, result;
(b) totals for 10 Jan–4 Dec 2026 per stream. No pass rule: this is a look at unseen data, reported whatever it shows.
Why a list will not match the live account trade for trade: the live EA also applies spread, news, session and
risk guards, sizes by account risk, and its limit orders fill on ticks; the list shows where the rules alone trade.
Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `f3be401`)

**Short answer: on 2026 data that none of the tests had seen, every version loses, including the rebuilt 12-hour sleeve that passed A376. The suggestion to install the rebuilt zip on the demo (C112) is withdrawn.**

### 1a. The week Mon 30 Nov – Fri 4 Dec 2026 (data ends Fri 21:19 IST)

| Bot | Trades | Wins | Result | Per 0.01 lot |
|---|---|---|---|---|
| Old live mix (7 limit-order streams, 2R) | 25 | 8 | -2.82R | -28.42 USD |
| Rebuilt bot (fresh_v long 12h, 2R) | 0 | 0 | 0 | 0 |
| Brain v2, best 10% (40 streams, 1R) | 149 | 75 (50.3%) | -8.64R | -239.29 USD |

Every trade with entry, stop, target, exit and times in IST and server time: `research/validation/week-trades-2026-11-30_to_12-04.csv` (174 rows). Two old-mix trades were still open when the data ended and are marked so.

Old live mix by stream, this week:

| Stream | Trades | Wins | R |
|---|---|---|---|
| fresh_v long 1h | 9 | 3 | -0.18 |
| fresh_v long 2h | 4 | 1 | -1.06 |
| fresh_v long 4h | 4 | 2 | +1.96 |
| fresh_v short 2h | 5 | 1 | -1.59 |
| qm long 1h | 2 | 1 | -0.91 |
| qm short 1h | 1 | 0 | -1.04 |

### 1b. Forward check, 10 Jan – 4 Dec 2026 (unseen data, frozen settings)

| Stream | Trades | Win % | Avg R | Total R |
|---|---|---|---|---|
| fresh_v long 1h | 307 | 30.3% | -0.143 | -44.0 |
| fresh_v long 2h | 191 | 30.9% | -0.134 | -25.5 |
| fresh_v short 2h | 195 | 41.0% | +0.114 | +22.2 |
| fresh_v long 4h | 107 | 29.9% | -0.183 | -19.6 |
| qm long 1h | 49 | 32.7% | -0.143 | -7.0 |
| qm long 4h | 9 | 33.3% | +0.092 | +0.8 |
| qm short 1h | 49 | 36.7% | -0.091 | -4.5 |
| old live mix (all streams) | 907 | 33.2% | -0.086 | -77.7 |
| fresh_v long 12h | 32 | 18.8% | -0.576 | -18.4 |
| rebuilt bot (all streams) | 32 | 18.8% | -0.576 | -18.4 |
| no brain (40 streams, 1R) | 20,060 | 47.3% | -0.123 | -2474.9 |
| brain best 10% (40 streams, 1R) | 4,713 | 46.8% | -0.124 | -586.5 |

Gold on this server closed near 4,318 at the end of 2025, 5,279 at the end of February 2026 and 3,739 on 4 December 2026: a fall of about 29% from the February close.

### 1c. What the numbers say
1. **The rebuilt 12-hour sleeve failed its first look at unseen data:** 32 trades, 18.8% wins, −18.4R in eleven months. Its worst drop in the 17-year test was −22.9R. It only buys, and gold fell hard. Together with A381's finding (slightly negative over 2013–mid-2019) the evidence for it is weak: it earns when gold trends up and gives it back when gold falls.
2. **The old live mix lost −77.7R over 907 trades** (33.2% wins). Its one profitable stream in 2026 is the sell side (fresh_v short 2h, +22.2R), which the 17-year test had rejected.
3. **The brain's lift did not carry into 2026:** best 10% wins 46.8% at −0.124R against 47.3% at −0.123R with no brain. Six of its 56 inputs (silver, euro, yen) were empty in 2026, which may explain part of it, not all.
4. **Nothing here supports running any version for money.** On a demo there is no loss either way, but the demo is now only a logging exercise.

### 1d. Limits
- The EA+MSNR 1h engine (the eighth live stream) is not in the list: it was not attempted in this run.
- The live EA adds spread, news, session and risk guards and fills on ticks, so the live history will not match this list trade for trade; streams, direction, levels and rough times should.
- Monday 30 Nov uses 5-minute bars (the server's 1-minute export restarts on 1 Dec), so that day's times are to the nearest 5 minutes.
- One qm long 1h trade on 4 Dec shows a stop $285 away; that is what the qm rule produces there, and it is one reason qm streams are erratic.

Run again: `cd 07-trading && python3 research/week_list.py /tmp/gold_m1_stitched.parquet /tmp/hx` (about 5 minutes; the stitched file is our M1 file + HF `bnq-ii/MT5_MetaQuotes-Demo_XAUUSD` 1m and 5m bars). Research only, not investment advice.

## 2. Follow-up, same day: why the live account shows 9 trades and this list shows 25
Akhil checked the list against the live account: the live bot took 9 trades in the week, the list has 25.
He is right that these are different things, and section 1a's label ("old live mix") read as if the list were the
live account. It is a simulation of the entry rules alone. What is known about the gap:
1. **Sizing rule (checked from the EA source and the 0.30% preset):** the EA skips a trade when the smallest lot
   (0.01) would risk more than 1.5 × its risk budget ($30 × strategy weight on $10K). That removes 6 of the 25
   (all four fresh_v long 4h trades and both qm long 1h trades, stops $36 to $285). 19 remain; the CSV now has a
   `live_size_rule` column marking them. This assumes the server runs the 0.30% preset.
2. **Gates the simulator does not have:** rollover, session close, spread, circuit breaker, news guard and
   blackout, daily loss / profit caps, market-calm check; and the EA cancels its pending orders whenever a gate
   closes. These explain some or all of the remaining 19 → 9, but which trades they removed can only be read
   from the live account's history or the EA's log on the server. Neither is reachable from here.
3. **Dollar amounts:** the list shows dollars per 0.01 lot for every trade; the live bot's lot can differ per
   trade, so dollars will not add up to the account's; prices, direction and R should be comparable.
What would settle it: the 9 live trades (MT5 History for the week). Each can then be matched to a row, and the
unmatched rows explained gate by gate.
Also asked: "earlier 48.9%, now 46.8%". Both are the same brain. 48.9% is its average over 2013–2026 (A381, 1R,
best 10%; 49.5% in A382); 46.8% is 2026 alone, a year it had not seen. No setting was changed between them.


## Correction, 5 Dec 2026 (A388)
The MetaQuotes-Demo export used for 2026 is stamped server time minus 2 hours, not UTC, so March–October 2026 bars were one hour off in this run. Re-run on the corrected clock: no verdict changed; 2026 figures moved (12-hour buys at 2R −7.4R instead of −4.2R; rebuilt-EA order handling −15.9R instead of −10.8R; old live mix −57.6R instead of −51.2R); the 9-of-9 live match (winter week) is unchanged. Details: `broker-data-backtest-2026-12-05.md` section 1a.
