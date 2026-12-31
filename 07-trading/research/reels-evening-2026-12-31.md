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

## Results (run 52980911745, simulated)

- **E1 failed in all four versions**, already in 2010 to 2017 (-$10,140 to -$15,982 on $10,000 with fixed lots). 2018 to 2024: -$7,974 (breakout, goal 2R; 1,861 trades, 582 wins, 1,279 losers) to -$16,446 (pullback, goal 2R). Left out: "check nearby resistance", which the reel doesn't define.
- **E2 is true and doesn't help the size:** after a big day another follows 20.7% of the time against 15.5% (2010 to 2017), 23.5% against 11.5% (2018 to 2024), 32.8% against 10.3% (2025 to 2026). Direction after a big up day: 47.5%, 53.4%, 62.5% up. Half size after a big day: better in 2018 to 2024
  (-$319 against -$1,207), worse in 2013 to 2017 (+$382 against +$752), so it fails its mark. The stops already grow with the ATR, which carries most of this.
