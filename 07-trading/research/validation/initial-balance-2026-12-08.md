# A453 Initial Balance "Madonna" (Akhil 8 Dec 23:47, Facebook reel, Drysdale Trading Group, shown on NQ 5-minute)

Research only, not investment advice. Reel watched frame by frame (52 frames) plus its caption.

## 0. What the reel says

At 10:30 New York, mark the first hour's high, low and midpoint (9:30-10:30) = the Initial Balance (IB). Do not trade the first hour.
- **Range day, "the Madonna":** the very first touch of an IB edge after the IB. Touching is not enough: a wick, a hold, no close through. Entry on confirmation, stop beyond the swing, target the IB midpoint.
- **Trend day:** price breaks out and holds beyond the range, then trade continuation in that direction.

## 1. Rules (pushed before any result; trials 600 and 601; count was 599)

Server time = New York + 7 h, so the IB is 16:30-17:30 server on M1 data; signals on completed 5-minute bars from 17:30 to 22:00 server; exit at 23:45 server. One trade a day per trial. Gates, spread $0.20, one trade at a time (A408 simulator), 2009-2026.

- **Trial 600, Madonna fade:** the first 5-minute bar after the IB whose high reaches the IB high or whose low reaches the IB low (the first touch of either edge). Short if it touched the high, its close is below the IB high and below its open; long mirror at the IB low. If the first touch closes through the edge or closes the wrong way, no fade that day. Entry next minute's open; stop = that bar's high + $0.10 (long: low - $0.10); target = IB midpoint.
- **Trial 601, breakout and hold:** the first 5-minute close beyond an IB edge, followed by the next 5-minute bar also closing beyond it (holds). Entry next minute's open in that direction; stop = IB midpoint; target = the edge + one IB height.
- Skip if the stop is under $1.50 or the target is not beyond the entry.
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the A442 money test; a fail changes nothing.

## 2. Results (run 9 Dec 2026; rules pushed first in `12bf2d7`)

**Both fail; both lose money after costs.**

| Trial | Trades | Win | Avg R | Before 2018 | After 2018 | Last 2 yrs | Doubled spread |
|---|---|---|---|---|---|---|---|
| 600 Madonna fade | 303 (683 first-touch days, most closed through or wrong colour) | 43.2% | -0.141 | -0.115 | -0.161 | -0.027 | -0.187 |
| 601 breakout and hold | 2,361 | 46.0% | -0.074 | -0.122 | -0.028 | -0.003 | -0.117 |

Read: on gold the 9:30-10:30 New York hour is not the day's balance the way it is on NQ (gold trades 23 h and its big moves come at 8:30 ET data and the London fix); the first IB touch more often runs through than reverses. Nothing changes in the bot. Trials now 601.
