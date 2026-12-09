# A464 "Tradefather" Q&A (Akhil 9 Dec 21:36, Facebook reel, GAPAT)

Research only, not investment advice. Reel watched frame by frame (40 frames, burned-in subtitles). It is a Q&A, not a full strategy. His answers: favourite setup = **price leaving a level**; market orders; **1-minute** chart; least favourite = sideways; last check = confirmation and a **clear path** ("a racetrack"); indicator = **8 and 21 EMA** (never RSI/stochastics); trade **any open** (8:00 / 9:30 New York, forex east coast).

## 1. Rules (pushed before any result; trial 607; count was 606)

Gold M1 2009-2026, two opens a day (server = New York + 7 h): London 10:00 server (3:00 NY) and New York 15:20 server (8:20 NY, COMEX gold open).
- Level = the first 15 minutes' high and low after the open.
- In the next 60 minutes, the first M1 close beyond that range ("price leaving a level") with EMA(8) above EMA(21) for a buy (below for a sell) on M1 closes = signal; one trade per open.
- Entry next minute's open (market order); stop = the other side of the 15-minute range; target 2R ("clear path"); exit 120 minutes after entry. Skip if the stop is under $1.50. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the money test; a fail changes nothing.

## 2. Result (run 9 Dec 2026; rules pushed first in `a7498ad`)

**Fails: 6,052 trades (6.5 a week), 39.4% wins, -0.055R a trade** (before 2018 -0.053, after -0.057, last two years -0.053, doubled spread -0.117; buys -0.064, sells -0.045). Breaking the opening range with the 8/21 EMA agreeing does not pay on gold after costs; the 1-minute open is mostly noise. Bot unchanged. Trials now 607.
