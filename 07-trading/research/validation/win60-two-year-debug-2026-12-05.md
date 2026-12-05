# A391: a 60% win rate, a two-year debug log, and last week trade by trade (5 Dec 2026)

Akhil (5 Dec 2026): "You are lying the numbers ... tweak the whole bot, increase the win % to 60 and do debugging
for last 2 year and show me trade by trade for last 1 week."
Reading taken: (1) find the target at which the 12-hour buy strategy wins at least 60% of its trades and see
whether it still makes money; (2) list every setup of the last two years with what the bot did and why, so the
bot's behaviour can be inspected line by line; (3) list last week's trades; (4) give price-and-time checkpoints
he can compare with his own MT5 chart, so the numbers do not rest on trust.

## 0. Runs and pass rule (written and committed before any result)
Part 1, broker data only (MetaQuotes-Demo 5-minute bars 2004–2026, `research/broker_backtest.py` method, live
gate rules, $0.20 spread, no commission; stress = $0.40 spread + $0.20 a trade): fresh_v long 12h at targets
0.7R and 0.6R. A380/A387/A388 already ran 2R, 1R, 0.75R (59.9% wins) and 0.5R (fails), so the 60% line lies
between 0.75R and 0.5R. 2 new trials (count 348 + 2 = 350).
PASS: win rate at least 60% over all years; average R above zero in 2004–2008, in 2009–2017 and in 2018–2026;
average R above zero at the stress cost over all years. A pass gets a demo preset. A fail is reported as a fail.
Part 2, read-out with no pass rule: the bot with the A389 demo settings (0.01 lot, stops up to $120) on the
minute data from 5 Dec 2024 to 4 Dec 2026, for 2R, 1R and whatever passes part 1: every setup with its outcome
(trade, skipped and why, rejected, cancelled), totals in R and in dollars at 0.01 lot, month by month.
Part 3: the setups and trades of 30 Nov–4 Dec 2026 for the same settings.
Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `861327e`)

**Short answer: a 60% win rate is reachable. At a 0.7R target the 12-hour buys win 61.1% of 1,042 trades over 2004–2026 and stay just above zero (+0.045R a trade). Both new targets pass the rule, thinly. Over the last two years the 60% settings won 64–67% of their trades and still lost about $45–50, while the 2R setting won 45% and made $524. Trials count is now 350.**

### 1a. Broker data, 2004–2026

| Target | Trades | Win % | Avg R | Total R | 2004–2008 | 2009–2017 | 2018–2026 | Avg R at stress cost | Years up | Worst drop | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.7R | 1,042 | 61.1% | +0.045 | +47.0 | +0.140 | +0.013 | +0.041 | +0.015 | 12 of 23 | 28.1R | PASS (thin) |
| 0.6R | 1,097 | 64.6% | +0.040 | +43.6 | +0.122 | +0.027 | +0.022 | +0.008 | 14 of 23 | 28.2R | PASS (thin) |
| for comparison: 2R (A388) | 727 | 40.6% | +0.170 | +123.9 | +0.295 | +0.121 | +0.169 | +0.147 | 15 of 23 | 22.2R | |

### 1b. Two-year debug log, 5 Dec 2024–4 Dec 2026 (minute data, 0.01 lot, stops up to $120)

| Target | Setups seen | Became trades | Skipped (trade already open, stop over $120, or gate shut) | Order cancelled by a gate | Order rejected | Win % | Avg R | Total in dollars | Worst drop in dollars | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2R | 276 | 57 | 144 | 69 | 6 | 44.6% | +0.318 | +523.62 | 869 | +671 | -164 |
| 1R | 276 | 71 | 108 | 90 | 7 | 59.2% | +0.184 | +294.01 | 715 | +471 | -173 |
| 0.7R | 276 | 83 | 87 | 98 | 8 | 63.9% | +0.086 | -49.98 | 661 | +330 | -345 |
| 0.6R | 276 | 87 | 79 | 101 | 9 | 66.7% | +0.067 | -43.10 | 576 | +277 | -285 |

Every one of the 276 setups, for each target, with entry, stop, target, what the bot did and why, fill and exit times and the result: `research/validation/two-year-setup-log-2024-12-05_to_2026-12-04.csv`.

Why 64% winners can lose dollars: at 0.01 lot a trade risks its stop distance. In the 0.7R log the 55 trades with stops up to $60 won 73% and made +$371; the 28 trades with stops above $60 (all from the volatile months of 2026) won 46% and lost −$421. A small target needs about 60% winners just to break even, and the big-dollar trades fell short of that.

### 1c. Last week, trade by trade (times IST; one entry carried in from Fri 27 Nov)

| Target | Order | Entry | Stop | Target price | Opened | Closed | Exit | Result |
|---|---|---|---|---|---|---|---|---|
| 2R | Fri 27 Nov 15:30 | 3647.94 | 3556.59 | 3830.62 | 27 Nov 18:50 | still open at data end | 3739.21 | +$91.28 floating |
| 1R | Fri 27 Nov 15:30 | 3647.94 | 3556.59 | 3739.28 | 27 Nov 18:50 | Thu 3 Dec 16:29 | 3739.28 | +$91.34 |
| 0.7R | Fri 27 Nov 15:30 | 3647.94 | 3556.59 | 3711.88 | 27 Nov 18:50 | Thu 3 Dec 15:30 | 3711.88 | +$63.94 |
| 0.6R | Fri 27 Nov 15:30 | 3647.94 | 3556.59 | 3702.74 | 27 Nov 18:50 | Mon 30 Nov 04:55 | 3702.74 | +$54.81 |
| 0.6R | Thu 3 Dec 03:30 | 3647.94 | 3570.45 | 3694.43 | 3 Dec 05:05 | 3 Dec 15:27 | 3694.43 | +$46.49 |

Other setups of the week (1 Dec 15:30, 3 Dec 03:30, 3 Dec 15:30, 4 Dec 03:30) were skipped because a trade was open, cancelled by the news gate before filling, or rejected because price was already under the buy level; each is in the CSV.

### 1d. Checkpoints Akhil can verify without trusting this report
MT5 shows server time (IST minus 3 h 30 min in winter).
1. H12 chart, Fri 27 Nov: price fell to 3647.94 at about 15:20 server time (the entry).
2. Thu 3 Dec about 12:00 server time: price passed 3711.88. His own live trade from the screenshots (buy 3656.29) closed at its target 3703.58 at 12:00:17 the same day.
3. Thu 3 Dec about 12:59 server time: price reached 3739.28. His own live buy at 3743.50 was filled at 20:13 that day, so price was above 3739 by then.
4. Any row of the CSV can be checked the same way: open the chart at the row's time and read the price.

### 1e. What was built
`presets/Demo_Rebuild_10K_win60.set`: the base demo preset with `inp_MixTargetR=0.7`. No code change. The 2R preset remains the one with the most evidence and the only one in profit, in dollars, over the last two years.

Run again: `cd 07-trading && python3 research/win60.py /tmp/mq_5m_all_srv.parquet /tmp/gold_m1_stitched_srv.parquet` (about 2 minutes). Demo only. Research only, not investment advice.
