# A472: "combine all, give me the best": the four demo bots replayed 1 Nov to 11 Dec 2026

Asked by Akhil, 11 Dec 2026 00:50 IST.

## 1. Rules, written before the run

**What is replayed.** Trades entered from 1 Nov 2026 to the end of the data (10 Dec 21:12 server time = 11 Dec 00:42 IST),
one lower-timeframe trade at a time, spread $0.20, open trades marked at the last price. Money at $100K and $10K, 0.30% risk.
Prices: broker spot to 4 Dec, then Yahoo GC=F 1-minute bars minus the measured futures-spot gap (`research/stitch_recent.py`).

| Bot | What is on |
|---|---|
| v1.2 | brain + volume profile + EMT + strong order blocks + ML gate (23 inputs, the EA's exported model) |
| v1.3 | v1.2 + the friend's M15 entry (24 h exit, 2 a day) |
| v1.4 | v1.2 with the news-tone ML gate (26 inputs, the EA's exported model) |
| All | v1.3 + the news-tone ML gate: every idea that is in the EA, switched on |

**How the best is chosen: not from this replay.** Six weeks is about 30 to 60 trades; the order of four bots over so
few trades is mostly luck, and picking the winner of it would be curve fitting. The final bot is the one the long
tests chose (2009/2012 to 2026, rules written first): the ML gate passed on five firms (A442), volume profile passed on
four (A451), strong order blocks did no harm (A462); the friend's entry failed three of five firms (A468), the news tone
failed (A471), the selector brain failed (A469). So **final = v1.2**, unless this replay shows a bug.
The replay is a report of what each bot would have done, nothing more. No setting is changed after seeing it.

**"Combine all".** A preset `Demo_v15_All_10K/100K` (= v1.3 preset + `inp_MixMLNews=true`) is added so the
all-on bot can be run on a demo. No EA code changes. Trial count stays 619 (no new idea is tested).

## 2. Results (11 Dec 2026, 01:40 IST)

Data to 10 Dec 21:17 server time (11 Dec 00:47 IST). $100K account, 0.30% risk, 1 Nov to 10 Dec:

| Bot | Trades | Wins | Losses | Result | Worst day | Max drawdown | 1-29 Nov | 30 Nov on |
|---|---|---|---|---|---|---|---|---|
| **v1.2 (final)** | 58 | 24 | 34 | **+$1,052 (+1.05%)** | -$803 | -$2,039 | +$1,966 | -$914 |
| v1.3 (+ friend) | 59 | 24 | 35 | +$761 | -$803 | -$2,039 | +$1,966 | -$1,205 |
| v1.4 (+ news) | 57 | 23 | 34 | +$981 | -$803 | -$2,074 | +$1,931 | -$950 |
| All on | 58 | 23 | 35 | +$690 | -$803 | -$2,074 | +$1,931 | -$1,241 |

$10K account (many small-weight trades cannot be placed at 0.01 lot): v1.2 21 trades, 14 wins, 7 losses, +$357.
The ML gate skipped 18 lower-timeframe signals. The friend's entry traded once (-$291).

v1.2 by week (trades, $): 2-8 Nov 19, -838 | 9-15 Nov 10, +1,344 | 16-22 Nov 5, +1,688 | 23-29 Nov 4, -228 |
30 Nov-6 Dec 12, +503 | 7-10 Dec 8, -1,417.
v1.2 by strategy ($): X 5min +1,045, News drift +640, Volume profile +621, Williams +477, 12h buy +3, Donchian M30 -16,
EMT -22, X 15min -351, Order block strong -531, Donchian H4 -813.

**Final = v1.2**, as the rule in section 1 says; the replay shows no bug and does not contradict it.
Trade lists: `final-bot-replay-{v12,v13,v14,All}-2026-12-11.csv`.

**Data notes (read before trusting the dollars).**
- 5-12 Nov: the broker file has 5-minute bars only and Yahoo's 1-minute bars reach back 30 days, so those 6 days are
  replayed on 5-minute bars (entries and stops are less exact). 13 Nov on: 1-minute bars.
- From 13 Nov the prices are futures minus the measured gap, except 1-4 Dec (real broker 1-minute bars). Not the
  broker's own ticks, so a demo will differ a little.
- **Correction.** The earlier replays (v1.2 on 9 Dec, v1.3 on 10 Dec) used one futures-spot gap ($24.84) for all days.
  GC=F rolled to the next contract on 25 Nov (gap about $0 before, about $26 after), so 19-24 Nov minutes were $24 too
  low in that file. Those days were outside the reported window but fed the indicators. Clean figures for 30 Nov on are
  in the table (v1.3: -$1,205 to 11 Dec 00:47 IST; reported on 10 Dec as -$930 to 19:14 IST). `stitch_recent.py`
  now measures the gap per day and is tested.
