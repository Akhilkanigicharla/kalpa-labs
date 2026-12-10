# A454 Candlestick reversal with confirmation (Akhil 8 Dec 23:50, Facebook reel "10 Candlesticks", Finance Wala)

Research only, not investment advice. Reel watched frame by frame (29 frames).

## 0. What the reel says

It is a guide to 10 candles (marubozu, big bull/bear, doji, dragonfly, gravestone, hanging man, hammer, inverted hammer, spinning top), and its own trading rule is: **never trade one candle alone; read the group: context + sequence + confirmation.** The one reversal it shows in context: a hammer (long lower wick, "rejection at lows") at the bottom of a downtrend, then green candles confirming (mirror: hanging man / gravestone at an uptrend top).

## 1. Rules (pushed before any result; trial 602; count was 601)

On H1 bars, 2009-2026:
- Context: the three bars before the signal candle each closed lower than the one before (downtrend). Mirror: three higher closes.
- Hammer (signal candle): body >= 5% of its range, lower wick >= 2 x body, upper wick <= body. Mirror (gravestone / shooting star): upper wick >= 2 x body, lower wick <= body.
- Confirmation: the next H1 bar closes above the hammer's high (mirror: below its low).
- Entry next minute's open; stop = hammer low - $0.10 (mirror: high + $0.10); target 2R; exit after 24 h. Skip if stop < $1.50. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the A442 money test; a fail changes nothing.

## 2. Result (run 9 Dec 2026; rules pushed first in `f6b0e61`)

**Fails clearly: 337 trades, 28.8% wins, -0.207R a trade** (before 2018 -0.150, after -0.256, last two years -0.407, doubled spread -0.231). Buys -0.221R, sells -0.192R.

Read: by the time the confirmation candle closes, price is already far from the wick, so the stop is wide and the 2R target rarely comes; gold's H1 trends keep running after a single rejection wick. Nothing changes in the bot. Trials now 602.
