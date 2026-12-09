# A460 Exhaustion Mean Theory "EMT" (Akhil 9 Dec 13:16, Facebook reel, G Street Trades, ES 5-minute; for the lower timeframes)

Research only, not investment advice. Reel watched frame by frame (49 frames, burned-in subtitles).

## 0. What the reel says

5-minute chart, two indicators (VWAP and a fast moving average). Price rips far away from VWAP; most traders try to short each new high and get run over. Wait for **exhaustion**: a candle that stalls and leaves a long wick at the top. Do not short the wick itself: enter when the **next candle closes/breaks below** the exhaustion candle, stop above the wick, target back toward the average (mean). Mirror for longs after a flush down.

## 1. Rules (pushed before any result; trial 605; count was 604)

Gold M1 2009-2026, completed 5-minute bars, 60 minutes after the server-day start to 22:00 server. Session VWAP time-weighted (A452 bands code); EMA(9) of 5-minute closes; ATR(14) of 5-minute bars.
- **Stretch (short):** at least 6 of the last 8 five-minute bars closed up, and the close is at least 2 x ATR above VWAP.
- **Exhaustion candle (bar k):** its high is the highest of the last 12 bars, its upper wick is at least half of its range.
- **Entry:** the first of the next 3 bars that closes below bar k's low; enter the next minute's open. Stop = bar k's high + $0.10. Target = EMA(9) at the entry bar's close. Exit at 23:45 server.
- Long: mirror (6 of 8 down closes, close >= 2 x ATR below VWAP, lowest low of 12, lower wick >= half, close above bar k's high).
- Skip if the stop is under $1.50 or the target is not beyond the entry. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the A442 money test as a lower-timeframe member (with the ML gate rules unchanged); a fail changes nothing.
