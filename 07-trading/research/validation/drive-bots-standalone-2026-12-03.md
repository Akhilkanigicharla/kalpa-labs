# Drive folder bots, each tested on its own (3 Dec 2026)

Akhil: "take it as separate and test it now". Each bot from the Drive folder was backtested as a standalone strategy, using its own entries, stops, targets, filters, sessions and timeframe. None was mixed into our bot (another session is testing 3 ideas as add-ons to it).

**Short answer:** none of the 7 comes close to our current bot. Over 21 years every gold bot loses money or makes about $0. Only Fib618 looks good over the last 2 years: +$879, and only 1 of 20 random-entry runs did as well. Over 21 years the same rules lose −$9,559, with 2 of 22 years positive, so the 2-year result is luck of the period. WakaWaka would fail an E8 account within 5 weeks.

Files: code `research/drive_bots_standalone.py`, tests `tests/test_drive_bots_standalone.py` (18 tests), numbers `reports/drive-bots-standalone-2026-12-03.json`.
Run again: `cd 07-trading && python3 research/drive_bots_standalone.py` (about 1 minute).

## Side by side: last 2 years (Jul 2024 to Nov 2026, the same gold H1 file as our final E8 run)

$10K account, 0.30% ($30) risk a trade, $0.40 cost a round trip, no new trades after a −1.5% day.

| Bot | Trades | Win % | Avg R | Profit | Worst day | Worst drop | Months + | At 2x cost | Random entry (avg of 20) | E8 breaches |
|---|---|---|---|---|---|---|---|---|---|---|
| **Our final E8 bot (A347)** | **2,201** | | | **+$8,696** | **−$174** | **−$503** | **26/29** | | | **none** |
| GoldTrend (H1) | 498 | 30% | −0.15 | −$2,166 | −$96 | −$2,270 | 11/29 | −$2,935 | −$1,339 | 8% max loss on 24 Apr 2025 |
| GoldTrend (M15, 60 days) | 121 | 36% | +0.01 | +$28 | −$94 | −$476 | 2/4 | −$155 | −$126 | none |
| ICT Sweep | 14 | 29% | −0.25 | −$106 | −$31 | −$168 | 3/12 | −$113 | +$18 | none |
| ICT RR Hybrid v8.1 | 110 | 28% | −0.20 | −$520 | −$123 | −$907 | 10/25 | −$587 | +$699 | none |
| RAJA HH/LL + FVG | 67 | 60% | +0.09 | +$178 | −$50 | −$222 | 14/25 | +$117 | +$32 | none |
| Fib618 V5 (H1) | 299 | 35% | +0.10 | +$879 | −$62 | −$419 | 19/29 | +$648 | −$135 (1 in 20 seeds beat it) | none |
| Fib618 V5 (M15, 60 days) | 58 | 28% | −0.03 | −$43 | −$74 | −$212 | 2/4 | −$106 | −$104 | none |
| Architecture doc, as written | **0** | | | | | | | | | |
| Architecture, "loose" (not the doc) | 43 | 47% | +0.14 | +$175 | −$30 | −$165 | 13/22 | +$163 | +$231 | none |

Our bot's 2,201 trades over 29 months compare with 14 to 498 trades here. No Drive bot made even a quarter of its profit.

## 21 years (gold H1, Jun 2004 to Sep 2025, broker server time)

| Bot | Trades | Win % | Avg R | Profit | Worst day | Worst drop | Years + | Months + | At 2x cost | Random entry | First 8% E8 max-loss breach |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GoldTrend | 5,622 | 35% | −0.06 | −$10,849 | −$136 | −$11,693 | 5/22 | 109/254 | −$26,957 | −$15,889 | Feb 2007 |
| ICT Sweep | 262 | 32% | −0.15 | −$1,209 | −$63 | −$1,469 | 6/22 | 66/167 | −$1,791 | −$466 | Jun 2019 |
| ICT RR Hybrid | 933 | 33% | −0.13 | −$632 | −$95 | −$2,106 | 11/22 | 97/213 | −$2,117 | +$302 | May 2014 |
| RAJA | 637 | 42% | −0.07 | −$1,295 | −$68 | −$2,003 | 9/22 | 96/229 | −$3,666 | −$2,580 | Feb 2019 |
| Fib618 V5 | 2,455 | 28% | −0.13 | −$9,559 | −$86 | −$10,304 | 2/22 | 96/254 | −$18,115 | −$8,922 | Feb 2005 |
| Architecture doc (scaled by ATR) | 5 | 40% | −0.21 | −$31 | −$43 | −$76 | 2/5 | 2/5 | −$38 | −$37 | never |
| Architecture "loose" (not the doc) | 576 | 42% | +0.00 | +$52 | −$62 | −$716 | 10/22 | 106/233 | −$769 | −$74 | never |

No bot broke E8's 2.5% daily limit, in either period. At $30 risk, one-position bots rarely lose $250 in a day. The 8% max-loss breaches come from slow bleeding, not from bad days. For comparison, our bot's 13 strategies, with the same weights, were positive in 22 of 22 years on this same 21-year file, at +0.19R a trade (`reports/long-history-gold-2026-11-27.json`). That run used a cost in % of price, not $0.40, so it is a close but not identical comparison.

## WakaWaka (no-stop martingale grid; shown for risk only, not a candidate)

| Data | Result | Max drawdown | Lowest equity | First E8 2.5% day | First E8 8% max loss | Days over 2.5% daily |
|---|---|---|---|---|---|---|
| AUDNZD/AUDCAD/NZDCAD H1, Feb 2024 to Dec 2026 | $10K grew to $45,473 | 35.1% | $6,775 | 19 Mar 2024 | 20 Mar 2024 (week 5) | 84 |
| Same pairs, daily bars, 2004 to 2026 | **stopped out 29 Apr 2026**; $1,127 left | 94.1% | $1,127 | Jul 2005 | Jul 2005 | 257 |

It shows the usual martingale pattern. It makes steady money until one trend comes along, then it gives everything back. In both runs it would have failed an E8 account within weeks. The H1 run up to 10.9 lots open at once on a $10K account.

## One-line verdict per bot

1. **GoldTrend:** reject. It loses in both periods and does worse than random entries with the same stop and target (−$2,166 against −$1,339 on 2y). The $8 stop cap is too tight for today's gold. The Marubozu trail almost never fires on H1 (4 of 498 trades).
2. **ICT Sweep:** reject. Only 14 trades in 2 years, −0.15R over 21 years, and worse than random in 85-90% of seeds.
3. **ICT RR Hybrid v8.1:** reject. It loses in both periods and random entries beat it (2y: +$699 random against −$520).
4. **RAJA HH/LL + FVG:** reject. It made +$178 on 2y (67 trades, equal to random), but its second half is negative and the 21-year result is −$1,295.
5. **Fib618 V5:** reject as a strategy. The 2-year +$879 (beats 19 of 20 random runs) does not hold: 21 years is −$9,559 with 2/22 years positive, and the 60 days of real M15 data are flat. Worth at most a note as "regime luck".
6. **Architecture doc:** as written it does not trade (0 trades in 2 years, 5 in 21 years; A315 found the same). The loose version that drops 4 filters is about 0R over 21 years.
7. **WakaWaka:** never run it. It hits E8 limits in week 5, and the daily run was stopped out after a 94% loss.

**Overall:** keep our bot as it is. Nothing here earns a place, as a standalone strategy or by replacing anything.

## How it was tested (same rules for every bot)

- **No code copied** (no licence on any file). Each bot's rules were rewritten in Python from my own reading of the file. The files were read as data only.
- **No look-ahead:** signals use closed bars only, and entry is at the next bar's open. Fib's buy/sell-stop fills inside the next bar, or the order expires. Inside a bar, the stop is checked before the target, and a gap through the stop fills at the open.
  - Tests: for every bot, the data is cut at sampled entry bars and the entry bar is replaced with a made-up ±$25 shock. Every entry must stay the same. A test with plain cuts checks that finished trades stay the same.
  - RAJA's armed signals and the Architecture setups are re-checked with data ending at the signal bar.
  - Mutation check: deliberately feeding next-bar ATR, EMA or close into the bots makes these tests fail. So the tests do catch look-ahead.
- **Costs:** $0.40 a round trip at 0.01-lot scale, plus a 2x run ($0.80). Our final bot used $0.30 per side; 2x covers it.
- **Account:** $10K fixed, $30 risk a trade, no compounding, no new entries after a −$150 day.
  - E8 daily breach: a day's worst point is at or below −2.5% of the day-start balance. That counts open trades at their worst bar extreme.
  - E8 max loss: the account touches $9,200.
- **Random baseline:** each trade is re-entered at a random bar, with the same side, the same stop distance and the same target distance (2R where the bot had no fixed target). There are 20 seeds and the same account rules apply.
- **Server time** = New York time + 7 h (the usual MT5 gold server). It is used for each bot's sessions and for E8 days.

## Choices where the original is buggy or unclear (all listed in the JSON "choices")

- **All bots:**
  - Each EA's own guards (3% day, $9,100/$9,000 floors) are replaced by the one E8 layer, so all bots are compared fairly.
  - Spread and news filters cannot be tested here (we have no history for them). The cost is charged instead.
  - Lot caps were kept where an EA has one (GoldTrend and Hybrid, 0.10 lot). Without the cap, Hybrid's tiny stops produced a −$888 day.
- **GoldTrend:**
  - Faithful to the file, including the $3-$8 stop clamp (the bug noted in the review).
  - The Marubozu trail is checked at bar closes, not every tick.
  - Its own timeframe is M15, which we have only for the last 60 days, so it runs on H1 for 2y and 21y.
- **ICT Sweep:** faithful. The dead "break-up" path is kept as written; it never trades.
- **Hybrid:**
  - The zigzag updates on every bar. The EA skips it outside the session, which looks unintended.
  - The 2-loss pause works properly. The EA reads deal profit without selecting the deal.
  - Its chart timeframe is not stated, so H1 was used.
  - After 5 swings it is always in "swing mode". The trend and breakout modes are effectively unused, as in the EA.
- **RAJA:**
  - The swing-id bug is fixed to match the evident intent: one signal per pivot per side, and pivot age counted correctly.
  - Close-on-opposite runs before the position check.
  - The trail is $5 start / $2 distance (2-digit gold).
  - H1 was used.
- **Fib (truncated file):** implemented its stated rules.
  - It uses the newest swing; the code takes the oldest.
  - Cooldown is 2 bars after a stop and 1 after a target. The function is missing from the file.
  - A stop order is rejected if the next bar opens past it.
  - Sizing is correct; the file's lot formula is 100x off.
- **Architecture:**
  - Reuses our own A315 regime, trend and setup code with 1 pip = $1, which is A315's reading.
  - Setup and trigger run on H1, because there is no 2-year M15/M5 data.
  - The 21-year run scales the doc's $ numbers by ATR.
  - Exits follow the doc: 50% closes at 1.5R with the stop moved to entry + 2 pips, the rest trails, and TP2 is 2.5R.
  - The "loose" version is reported separately and clearly marked as not the doc.
- **WakaWaka:**
  - Each level's lot is the previous lot times the multiplier: 0.2, 0.2, 0.4, 0.8, 1.6, 2.56 …
  - One level per bar, added only when price is a full step past the deepest level.
  - The margin check assumes 1:100 leverage, and stop-out is at a 50% margin level.
  - Swaps are ignored, which makes the result look better than reality.
  - It runs on H1 and daily bars, not M15, so it has fewer chances to add levels than the real EA.

## Limits (say these when quoting the numbers)

- 4 of 6 gold bots were built for M15/M5. On H1 a "candle" is 4-12 times bigger, so these are tests of the same rules on a slower clock, not of the exact live EA.
  - The M15 check covers only 60 days (Sep-Dec 2026) and is too short to judge anything.
- The 21-year file is a different feed (broker XAUUSD) from the 2-year file (GC=F futures). They overlap from Jul 2024 to Sep 2025.
- The E8 daily-breach check uses bar extremes and counts a trade's worst point on the day it exits.
- At 0.30% risk, a lot rounded to 0.01 would make the real risk differ by up to about 20% on single trades. This was ignored.
- Research only, not investment advice.

## Anything Akhil must do

Nothing. No account, data or money is needed. If any idea is ever wanted as code from a "Raju" file, his written OK is still required. These results give no reason to ask.
