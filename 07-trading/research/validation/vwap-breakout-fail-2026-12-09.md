# A455 VWAP "breakout fail" (Akhil 8 Dec 23:53, Facebook reel "VWAP for cavemen", Drysdale Trading Group, NQ 5-minute)

Research only, not investment advice. Reel watched frame by frame (28 frames) plus its caption ("Breakout fail. Look for trade back toward VWAP. Even caveman use stop loss.").

## 0. What the reel says and how it differs from A452

Same VWAP and bands as A452, but a different trigger: price **closes above the top band** (breakout), then **can't stay up there** and the next candle **closes back inside**: sell, stop above the high, target VWAP. Mirror at the bottom band: buy. A452 tested a single-candle wick rejection; this tests the two-candle failed breakout.

## 1. Rules (pushed before any result; trial 603; count was 602)

- Bands exactly as A452 trial 598: server-day session VWAP of the typical price, time-weighted, +/- 2 weighted standard deviations; M1 2009-2026.
- On completed 5-minute bars, from 60 minutes after the session start to 22:00 server: bar k closes above the upper band and bar k+1 closes back below it = sell (mirror for buy at the lower band). No balance-day filter (the reel names none).
- Entry next minute's open; stop = the higher of the two bars' highs + $0.10 (buy: lower low - $0.10); target = VWAP at bar k+1's close; exit at 23:45 server; at most 3 per session. Skip if the stop is under $1.50 or VWAP is not beyond the entry. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the A442 money test; a fail changes nothing.

## 2. Result (run 9 Dec 2026; rules pushed first in `78bcfc5`)

**Fails: 2,351 trades, 45.6% wins, -0.076R a trade** (before 2018 -0.050, after -0.087, last two years -0.080, doubled spread -0.151). Same answer as A452: on gold, a failed band break does not reliably return to VWAP after costs. Bot unchanged. Trials now 603.
