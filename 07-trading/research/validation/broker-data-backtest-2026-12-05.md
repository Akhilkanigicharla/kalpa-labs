# A388: backtest on the broker's own data, 2004–2026 (5 Dec 2026)

Akhil (5 Dec 2026): "Do real data back testing."
Reading taken: run the bot that came out of A386/A387 on price bars that come from his own broker's server
(MetaQuotes-Demo) and nothing else, for as long a history as that server has, with every setting frozen.
Other reading (MT5's own Strategy Tester on the server) cannot be done from here: there is no MT5 terminal in
this cloud workspace. It stays the final check and is noted as the next step.

## 0. What is run, fixed before any result
Data: Hugging Face `bnq-ii/MT5_MetaQuotes-Demo_XAUUSD`, 5-minute bars exported from the MetaQuotes-Demo server,
June 2004 to 4 Dec 2026 (no licence stated; analysis only, not redistributed). Its 2026 one-minute bars already
reproduced Akhil's 9 live trades to the cent (A384). Checked first: bars per year, and its clock against our
other source in one summer and one winter month.
Simulator: `research/live_gates.py` unchanged, fed 5-minute bars instead of 1-minute (fine for a 12-hour
strategy: entries and exits are timed to 5 minutes). Live gate rules, $0.20 spread, no commission; stress cost
$0.40 spread + $0.20 a trade. News: our event file starts in 2009, so 2004–2008 has only the ISM/ADP rule dates.
Settings, all frozen from A386/A387: fresh_v long 12h, live-EA order handling, targets 2R, 1R and 0.75R.
Reported: whole period; 2004–2008 (data no test here has used: the holdout); 2009–2017; 2018–2026; every year;
the worst peak-to-valley drop in R; and 2009–2026 beside the earlier source's result for the same years.
No tuning and no new trials (3 settings already counted). Read-out agreed beforehand: a holdout above zero
supports the strategy; a holdout below zero weakens it, and the report says so plainly.
Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `98edb93`)

Data: 1,509,570 five-minute bars from the MetaQuotes-Demo server, 2004-06-11 to 2026-12-04 (server time).

**Short answer: on the broker's own data the 12-hour buy strategy is positive over 22.5 years at all three targets, and positive in the 2004–2008 years that no test here had used. The 2R setting is the strongest; the two higher-win-rate settings are weak in 2009–2017.**

| Target | Period | Trades | Win % | Avg R | Total R | Worst drop | Avg R at stress cost |
|---|---|---|---|---|---|---|---|
| 2R | 2004-2008 (holdout) | 123 | 44.7% | +0.295 | +36.3 | 11.6R | +0.304 |
| 2R | 2009-2017 | 298 | 38.6% | +0.121 | +36.0 | 22.2R | +0.079 |
| 2R | 2018-2026 | 306 | 40.8% | +0.169 | +51.6 | 13.8R | +0.154 |
| 2R | all | 727 | 40.6% | +0.170 | +123.9 | 22.2R | +0.147 |
| 1R | 2004-2008 (holdout) | 153 | 56.9% | +0.158 | +24.2 | 11.9R | +0.139 |
| 1R | 2009-2017 | 391 | 50.9% | +0.022 | +8.5 | 24.9R | -0.005 |
| 1R | 2018-2026 | 385 | 55.1% | +0.102 | +39.4 | 10.0R | +0.084 |
| 1R | all | 929 | 53.6% | +0.078 | +72.1 | 24.9R | +0.055 |
| 0.75R | 2004-2008 (holdout) | 164 | 64.6% | +0.162 | +26.6 | 9.4R | +0.126 |
| 0.75R | 2009-2017 | 425 | 57.9% | +0.013 | +5.7 | 24.7R | -0.014 |
| 0.75R | 2018-2026 | 422 | 60.2% | +0.055 | +23.2 | 13.2R | +0.031 |
| 0.75R | all | 1011 | 59.9% | +0.055 | +55.5 | 25.1R | +0.027 |

Years above zero: 2R 15 of 23, 1R 14 of 23, 0.75R 14 of 23.

Year by year, 2R (trades / total R): 2004 17/+13 · 2005 25/-7 · 2006 30/+10 · 2007 24/+20 · 2008 27/+0 · 2009 32/+12 · 2010 35/+9 · 2011 25/+4 · 2012 32/+10 · 2013 31/-3 · 2014 32/-0 · 2015 31/-7 · 2016 41/-2 · 2017 39/+14 · 2018 41/-6 · 2019 36/+4 · 2020 28/+7 · 2021 42/-1 · 2022 31/+4 · 2023 40/+15 · 2024 30/+16 · 2025 33/+15 · 2026 25/-2

Year by year, 1R (trades / total R): 2004 22/+10 · 2005 33/-9 · 2006 34/+9 · 2007 29/+13 · 2008 35/+1 · 2009 42/+8 · 2010 42/+2 · 2011 33/+5 · 2012 44/+1 · 2013 44/-2 · 2014 46/-2 · 2015 38/-6 · 2016 48/-6 · 2017 54/+8 · 2018 56/-6 · 2019 52/+6 · 2020 39/+7 · 2021 49/-5 · 2022 37/-1 · 2023 45/+11 · 2024 39/+15 · 2025 41/+13 · 2026 27/-1

Same years on the two sources (2009–2026): 2R broker 5-minute 604 trades +0.145R, earlier minute source 594 trades +0.159R; 1R broker 5-minute 776 trades +0.062R, earlier minute source 764 trades +0.083R; 0.75R broker 5-minute 847 trades +0.034R, earlier minute source 838 trades +0.040R.

Every trade (entry, stop, target, exit, result): `research/validation/broker-data-trades-12h-2004-2026.csv`.

### 1a. A clock error found on the way, and what it changed
The check in section 0 showed that this export is not UTC all year: it is stamped broker server time minus 2 hours, which equals UTC in winter and UTC+1 in summer (confirmed against our other source in Jan and Jul 2015 and Jul 2021, and against OANDA minute bars in Jul 2026). A383–A387 had treated its 2026 bars as UTC, so from March to October 2026 their bars sat one hour off the broker's.
- The week of the live match (30 Nov–4 Dec) is winter time: the 9-of-9 match is unchanged.
- All of A384–A387 were run again on the corrected clock. No verdict changed. What moved is 2026: 12-hour buys at 2R −7.4R (was −4.2R), the rebuilt EA's order handling −15.9R (was −10.8R), the old live mix −57.6R (was −51.2R). Long-run averages moved in the third decimal.
- A first run of this backtest with the wrong clock gave the 2R setting +0.111R over all years instead of +0.170R: the result is sensitive to where the 12-hour bars are cut, and the correct cut is the broker's.

### 1b. What the numbers say
1. **The holdout supports the strategy**: 2004–2008, 123 trades, +0.295R a trade at 2R, and positive at the other two targets.
2. **2R is the setting with the most evidence**: positive in every block, at the stress cost, 15 of 23 years. Worst drop 22R.
3. **The 54%- and 60%-win settings earn less and are fragile**: in 2009–2017 they made about +0.02R and +0.01R a trade and were below zero at the stress cost.
4. **It is slow and has long flat spells**: about 32 trades a year at 2R; 2013–2016 and 2018 were down years; 2026 is down so far.
5. **In money, by arithmetic from the table** (about $40 risked a trade on $10K): 2R made about +124R ≈ $5,000 in 22.5 years, roughly $220 a year, with a worst drop near $900. That is the scale of this edge.

### 1c. Limits
- Bars, not ticks, and one fixed spread. MT5's own Strategy Tester with real ticks on the server is the remaining check; it needs the PC.
- Early years have thinner 5-minute coverage (2004–2006), and news gates before 2009 use only the ISM/ADP rule dates.
- The dataset is a third party's export of the broker feed; it matched 9 live trades to the cent, which is why it is trusted here.

Run again: `cd 07-trading && python3 research/broker_backtest.py /tmp/mq_5m_all_srv.parquet` (about 1 minute). Numbers: `reports/broker-data-backtest-2026-12-05.json`. Research only, not investment advice.
