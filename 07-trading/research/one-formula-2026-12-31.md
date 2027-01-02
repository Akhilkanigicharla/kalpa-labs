# One gold formula made of several small ones (A642)

Akhil, 31 Dec 2026: "deviate a new formula which combines or beats existing all the formulas".

Written and committed before any result of this file. **Known when it was written:** all our earlier results (nothing passed), the 72 let-it-run settings (A640), and Antigravity's blind check pasted by
him at 5:18 PM (its quiet-Asian-morning breakout was positive in all three periods, and the H4 breakout and the daily range breakout were its best setups). So parts 1 to 3 below were picked with later years in view. 2018 to 2024 is
a weaker proof than it looks and 2025 to 2026 is no clean test at all. Only new trades on the demo can be one. Everything is SIMULATED. Code: `research/one_formula.py`.

## The idea, and why it could work where each part fails

One edge with a t of 1.5 can't be told from luck. Four edges with a t of 1.5 that don't lose at the same time give about 1.5 x sqrt(4) = 3.0 together, with a much
smaller drop for the same profit. This is how trend funds live (many weak bets, sized by risk). It only works if the parts have different reasons, so each part has one:

1. **H4 breakout** (trend): close beyond the 20 bars before it, stop 2 ATR, out at the opposite 10-bar channel. Slow money keeps following for days.
2. **Daily range breakout** (volatility): price travels half of yesterday's range from today's open. Stop the same distance; out at the first later open in profit or the seventh day's open.
3. **Quiet Asian morning** (compression): the range 00:00 to 08:00 is at most 45% of yesterday's; an M5 close outside it between 08:00 and 16:00, with yesterday's 20-day trend; stop on the other side; flat at 22:00. (Antigravity's idea.)
4. **Five-day break** (trend, slower trigger): first touch beyond the last five days, stop 1.5 daily ATR, goal twice the risk. The closest of our 88 reel rules.
5. **Long trend** (time-series momentum, Moskowitz, Ooi, Pedersen 2012): the majority of the 21, 63 and 252-day moves; in at 02:00, stop 3 daily ATR, out when the majority turns.
6. **Time of day**: eight three-hour windows, bought and sold, stop one daily ATR, out at the window's end. A window is only used in a year if the years before it show t of 2 or more after double costs.

## How they are put together (12 versions, all counted)

- **Sizes, set each January from earlier years only:** (a) the same risk for every part; (b) risk by inverse variance and correlation of the weekly results, no view on profit; (c) the
  same with each part's own past average, pulled halfway to the common average, and zero for a part whose past average is below zero. Stops are in ATR, so every trade is already sized by volatility.
- **Trade or skip:** none, or a small boosted-tree brain that has seen only earlier years and skips the third of trades it expects least from (trend, ADX, 12-month move, gold volatility against real
  volatility, dollar, yields, funds' positions, hour, big releases, the part's own last ten trades).
- **Exits:** plain, or Akhil's exact trailing steps on every trade.
- 3 x 2 x 2 = 12. Average risk 0.5% a trade, the bot's own limits: 0.01 lot steps, at most 2% open, 10 trades a day, 1% day stop. Double costs, slippage and night fees.

## Marks

- Each part is learned walk-forward. **Choose** on 2013 to 2017: at least 100 trades and a profit, then the highest weekly t. **Check** on 2018 to 2024. 2025 to 2026 is shown only if the check passes, and marked as seen before.
- **Pass:** 100 trades or more, profit, profit factor 1.10 or more, 5 of 7 good years, worst drop under $1,500, better than 95 of 100 copies of the same trades on random days, weekly t above the luck line for 34 + 1 + 72 + 5 + 12 = 124 tries.
- **It must also beat** (profit divided by worst drop, 2018 to 2024): every part alone, the bot's current list under his steps, and 95 of 100 mixes with random sizes.
- **Then the harder test:** one minute later; 0.30 dollars more on every trade; double slippage; shuffled direction; each year alone; box 35 to 55%, trend 10 to 50 days, box end 07:00 to 09:00; the account at $10,000, $5,000 and $2,000 with real lot steps.
- If it fails, the closest version and what stopped it are named. Losers are always shown. Nothing goes on the demo without his yes.

## Antigravity's numbers, checked beside it

The same engine runs its five setups exactly as the written message says (no night fees, no slippage, spread 0.20 and 0.40, exits A and B), and its quiet-morning rule from its own text. Its answer doesn't say: one trade a day or more, whether the box
must have a minimum size, and what "trend" is exactly. We take one trade a day, no minimum beyond the $1.50 stop, and yesterday's close against its 20-day average.

## Added at 7:40 PM, before the result of the mix was known: Antigravity's own new formula, rebuilt from its rules

The first run stopped on a bug (a day that ends after the last price) before any mix was tried; only the check of Antigravity's first numbers had printed. Fixed, nothing in the rules changed.

Akhil pasted Antigravity's second answer (GOLD_3S_RP_VT, its own verdict: promising, not a pass). `research/gold3s.py` rebuilds it from the written rules only:
three parts (Asian box breakout without a size limit, H4 breakout with buys only when real yields or the dollar fall, a buy on the first two trading days of the month), sizes by
inverse risk and correlation from earlier years, scaled by volatility. It runs with Antigravity's costs (spread 0.20 and 0.40, three times wider at rollover and at big news, 0.05 slippage a side, 6.5% a year night fee
on buys) and with ours. Then the same marks as above, and these extra questions, written before the run:

1. Do we get its numbers (2,144 trades, 41.4% wins, +148.45 weighted R, worst drop 29.5)?
2. Is the month-start buy real? The same rule on every other pair of trading days in the month (3 and 4, 5 and 6, ... 19 and 20): where does the first pair rank? One in nine by luck.
3. Do the yield and dollar gates help, or would any gate? The same gates with the data shifted by 1 to 10 whole years.
4. What is left without the best five trades of each year, one minute later, and at $10,000, $5,000 and $2,000 with real lot steps and the bot's own limits?
5. What do his exact trailing steps do to it?
6. It tried 90 rules on these prices and we had tried 124: the luck line for both is 214 tries.

## Results (run 52978470095, simulated) and one last mix, written before it runs (8:40 PM)

- Antigravity's formula is real as written: our rebuild has 2,144 trades (the same), 41.37% wins (the same) and +150.88 weighted R against its +148.45 for 2013 to 2024. At its first check our program and its program agreed too (11,621 against 11,515 trades, +841.61 R against +852.65 R).
- It is the best thing we have tested: $10,000, 2018 to 2024, our costs: 1,264 trades, 424 wins of a quarter of the risk or more, 85 tiny wins, 755 losers, +$1,870, worst drop $1,578, profit factor 1.11, 5 of 7 good years; it beats 300 of 300 random copies. It fails the luck line (t 1.20 on the account, 2.42
  in its own daily sizes for 2013 to 2024; needed 2.79 for 214 tries), the drop is $78 over the mark, and without the best five trades a year it loses.
- Month-start buys: the first pair of trading days is the best of the pairs only in 2018 to 2024; in 2013 to 2017 it earned +0.9 R. Weak. The yield and dollar gate: the same gate with data from 2 or 7 years before does as well, so the gate itself adds nothing sure.
- Our own six-part mix failed: +$840, worst drop $1,370, 4 of 7 good years, beats 91 of 100 random copies and 86 of 100 random mixes, and the H4 breakout alone has a better profit for its drop.
- No time-of-day window had t of 2 in earlier years, so that part never traded. The trade-or-skip brain had no skill (rank correlation -0.02 and 0.00).

**The last mix (2 tries, 221 in all):** the only part of ours that earned in both periods under both exits is the five-day break (stop 1.5 daily ATR, goal twice the risk). It joins Antigravity's three as a fourth part, total risk unchanged, sizes by Antigravity's own yearly rule. Plain exits, and Akhil's exact steps on
every trade. It was picked with all the years in view, so a good number here proves nothing by itself; it only decides what is worth watching on the demo. It replaces the three-part formula only if profit per dollar of drop is higher in 2013 to 2017 AND in 2018 to 2024.

## Result of the last mix (run 52982878271, simulated)

| $10,000, our costs | Trades | Wins (a quarter of the risk or more) | Tiny wins | Losers | Result | Worst drop | Profit factor | Good years |
|---|---|---|---|---|---|---|---|---|
| Four parts, plain, 2018 to 2024 | 1,398 | 478 | 85 | 835 | +$1,812 | $1,105 | 1.11 | 5 of 7 |
| Three parts, plain, 2018 to 2024 | 1,264 | 424 | 85 | 755 | +$1,870 | $1,578 | 1.11 | 5 of 7 |
| Four parts, Akhil's exact steps, 2018 to 2024 | 1,625 | 404 | 545 | 676 | +$1,199 | $1,145 | 1.09 | 5 of 7 |
| Three parts, Akhil's exact steps, 2018 to 2024 | 1,381 | 352 | 441 | 588 | +$1,155 | $1,325 | 1.08 | 5 of 7 |

- **It replaces the three-part formula:** profit per dollar of drop is higher in both periods, under both exits (plain 4.63 against 4.56 and 1.64 against 1.19; his steps 5.16 against 4.05 and 1.05 against 0.87). The 2013 to 2017 gain with plain exits is tiny.
- **Not proven.** Plain misses one mark, the luck line (t 1.26, needs 2.80 for 221 tries). His steps also miss the profit factor (1.09, needs 1.10). Without the best 1% of trades both lose (-$530 and -$1,071).
- 2025 to 2026 (seen before): plain 119 trades, +$1,020, 243 skipped because the smallest lot is too big; his steps 138 trades, +$1,217, 277 skipped. At $5,000 only 37 and 50 trades fit.
- Asian morning breakouts lost in 2018 to 2024 (-3.5 R, and -9.4 R with his steps) and earned in 2013 to 2017 and 2025 to 2026.
