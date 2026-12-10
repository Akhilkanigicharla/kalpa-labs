# A456 "3 Candle Top Down" (Akhil 8 Dec 23:56, Facebook reel, SachinTRW, shown on NIFTY)

Research only, not investment advice. Reel watched frame by frame (31 frames, Hindi on-screen text).

## 0. What the reel says (1 day, 1 hour, 2-5 min)

1. **Daily:** price breaks yesterday's low (PDL) and comes back = liquidity sweep, sellers trapped: bias long (only look for buys). Mirror at PDH: bias short.
2. **1 hour:** mark the previous candle's range. Price goes below its low and turns (rejection) = buyers active.
3. **2-5 min:** let price move up; the last down candle before the move is the order block. When price comes back to it: entry. Stop below the order block. Target 1: entry-timeframe high; big target: the 1-hour high.

## 1. Rules (pushed before any result; trial 604; count was 603)

Server days, gold M1 2009-2026, one trade a day.
- **Step 1 (bias):** long bias once today's low has gone below yesterday's low and a 5-minute bar has then closed back above yesterday's low; short mirror at yesterday's high. The first bias of the day counts; ignore the day if both happen in the same 5-minute bar.
- **Step 2 (1 h):** after the bias, the first completed H1 bar whose low is below the previous H1 bar's low and that closes above it (long; mirror for short). Range high = that previous H1 bar's high (short: range low = its low).
- **Step 3 (5 min):** after that H1 bar, the first 5-minute close above the highest high of the 6 bars before it (break). Order block = the last 5-minute bar that closed down among those 6 bars (none: no trade). Entry when a later M1 bar's low touches the order-block high (within 2 hours of the break), at the next minute's open; stop = order-block low - $0.10; target = the 1-hour range high (big target). Short mirror.
- Exit at 23:45 server. Skip if stop < $1.50 or the target is not beyond the entry. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the A442 money test; a fail changes nothing.

## 2. Result (run 9 Dec 2026; rules pushed first in `fc219c8`)

**Fails: 504 trades, 34.9% wins, -0.055R a trade.** Before 2018 +0.110, after -0.125, last two years -0.116, doubled spread -0.092; buys -0.112R, sells +0.009R. It worked on old gold and stopped working. Bot unchanged. Trials now 604.
