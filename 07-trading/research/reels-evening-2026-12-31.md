# Two gold ideas from the reels of 31 December 2026, 7:18 to 7:26 PM (A643)

Written before any result. SIMULATED, OANDA M1 2010 to 11 December 2026, double costs, slippage, night fees, the bot's own account limits. Code: `research/reels_evening.py`.

- **E1, EMA 20 channel on M15** (ChartWala360; its chart is marked as made-up data and it claims no result). Two lines: EMA 20 of the highs and of the lows. The caption and the voice give two rules, so both are tested.
  - Pullback (caption): a close above the upper line starts an uptrend, a close below the lower line ends it. In an uptrend, buy at the first touch of the lower line after a close above the upper one. Mirror for sells. Stop
    one ATR(14) below the line (ours: the reel says only "below").
  - Breakout (voice): the first close above the upper line after a close that wasn't. Stop at the lowest low of the last 10 bars. Mirror for sells. "Check nearby resistance" can't be coded without guessing: left out.
  - Goal: not stated in the reel; ours is twice the risk. Beside it Akhil's exact trailing steps. 2 x 2 = 4 tries. One trade at a time.
- **E2, do big days follow big days** (Probably Profitable). A big day: high minus low of 1.5 times the 20-day average range or more (2% is a Nasdaq figure). Counted on 2010 to 2017 and 2018 to 2024. It says nothing about direction, so its only use is
  size: the same six parts of `one_formula.py` with half the size on the day after a big day, against normal size. 1 try.
- **Marks:** 2010 to 2017: 100 trades, a profit, 5 good years of 8. Then 2018 to 2024 by the usual pass line (profit factor 1.10, 5 of 7 good years, drop under $1,500, weekly t above the luck line of all 219 tries). E2 passes if both the drop is smaller and
  the profit per dollar of drop is higher in both periods.
