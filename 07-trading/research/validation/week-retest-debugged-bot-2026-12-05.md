# A390: last week re-tested with the debugged bot (5 Dec 2026)

Akhil (5 Dec 2026): "Do retest for last week and show me trade by trade: target, entry and exit and everything."
Reading taken: run the bot as it stands after A389 (12-hour buys, 0.01 lot, stops up to $120, orders cancelled on
every gate) on the broker's minute data for the last two weeks, and list every setup with what happened to it.
Nothing was tuned; this is a read-out, not a test with a pass rule. Data ends Fri 4 Dec 2026 21:19 IST.

## Every 12-hour setup, 23 Nov–4 Dec 2026 (times IST)
| Order time | Entry | Stop | Risk at 0.01 lot | 2R target | 1R target | What happened |
|---|---|---|---|---|---|---|
| Fri 27 Nov 15:30 | 3647.94 | 3556.59 | $91.34 | 3830.62 | 3739.28 | **Filled 27 Nov 18:50.** 2R: still open at data end, price 3739.21, floating +$91.28. 1R: target hit Thu 3 Dec 16:29, +$91.34. |
| Sat 28 Nov 03:30 | 3565.10 | 3474.20 | $90.90 | 3746.90 | 3656.00 | Skipped: a trade was already open |
| Tue 1 Dec 15:30 | 3625.98 | 3542.43 | $83.54 | 3793.06 | 3709.52 | Skipped: a trade was already open |
| Thu 3 Dec 03:30 | 3647.94 | 3570.45 | $77.49 | 3802.91 | 3725.42 | Skipped: a trade was already open |
| Thu 3 Dec 15:30 | 3694.12 | 3618.40 | $75.71 | 3845.54 | 3769.83 | Skipped: a trade was already open |
| Fri 4 Dec 03:30 | 3735.80 | 3661.51 | $74.30 | 3884.40 | 3810.10 | 2R: skipped, trade still open. 1R: order rejected, price was already below the buy level |

## Reading it
- One trade in two weeks, entered the Friday before last week, as expected of a strategy that trades about 3 times a month.
- 1R setting: one closed trade, +$91.34 (+1R). 2R setting: no closed trade; a floating profit is not a result.
- The same days on the old live bot (real account): 9 closed trades, −$22.19 (A384).
- The entry on 27 Nov has a $91 stop. The demo setting before A389 (stops up to $67.50) would have skipped it.
- One trade says nothing about the edge; the 22-year table in A388 is the evidence.
Full list with server times: `research/validation/week-retest-debugged-bot-2026-11-23_to_12-04.csv`.
Run again: `cd 07-trading && python3 research/week_retest.py /tmp/gold_m1_stitched_srv.parquet`. Research only, not investment advice.
