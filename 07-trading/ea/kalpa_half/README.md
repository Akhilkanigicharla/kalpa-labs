# Demo handover, 1 Jan 2027, fourth version (8:30 PM IST)
**New since the third version**
1. `sources/` holds the full source of all four bots, in the folders they compile from (KalpaGold4 in sources/kalpa_gold4, KalpaExtra in sources/kalpa_everything, KalpaHalf in sources/kalpa_half, KalpaEvery in sources/KalpaEvery). Keep the folders side by side. Every include file was checked to be there. All four compiled with 0 errors.
2. Gold4Extras.mqh is beside KalpaGold4.mq5 (it came into the folder at 7:16 PM, after the first copy was taken).
3. No two bots share a magic number any more: martingale is now 770550 (was 770600, KalpaEvery's own), the 4x hedge 770560. The formula (770400) and the grid (770500) are unchanged, so nothing that runs has to be touched.
4. **KalpaHalf.ex5, new: the version for about 10 trades a day** (Akhil, 7:18 PM: "let's say final version take 10 trades a day total 50 in 5 days so prepare it accordingly").

## KalpaHalf: how to put it on
- Its own XAUUSD M5 chart beside the formula and the grid, settings `Half_ten_a_day_demo.set`, magic 770900 to 770947 (770900 + half hour of the day). `Half_67win_demo.set` is the same bot asked for fewer trades (the one that wins about 67%); run one of the two, never both.
- It needs what KalpaGold4 needs: kalpa_market.csv in MQL5/Files, EURUSD, USDJPY and XAGUSD in Market Watch, about 7 days of 1-minute and 90 days of hourly gold history.
- It stops for the day when it, the formula and the grid have opened 15 together, and after losing 1% in a day itself. 2% open risk over every gold trade of the account.
- Log: kalpa_half_log.csv. Every half hour it writes a SEEN line with both answers of the brain, traded or not.
- Checked: its own code decided the same as the test in 2,330 of 2,400 half hours of real prices (the rest hang on one slow average that the test updates and the bot keeps fixed); no loser closed by anything but the stop; at most 15 trades in a day.
- If the everything version goes on the same account, it takes room from the 2%: then expect fewer trades here.

**SIMULATED, $9,777, all costs. 10 trades a day is not reached inside the 2% limit: 8 to 9.4 a day is the most. About half of the days have 10 or more.**

| | 2013 to 2021 | 2022 to 2024 | 2025 to 11 Dec 2026 |
|---|---|---|---|
| Formula alone | +$4,736, 0.86 a day: 489 real wins, 821 tiny wins, 716 losers, worst drop $593 | +$270, 0.9 a day: 166 real wins, 291 tiny wins, 248 losers, worst drop $729 | +$3,826, 0.69 a day: 117 real wins, 140 tiny wins, 94 losers, worst drop $861 |
| Formula and its grid | +$6,465, 2.63 a day: 1,503 real wins, 2,449 tiny wins, 2,235 losers, worst drop $1,244 | +$618, 2.47 a day: 430 real wins, 795 tiny wins, 705 losers, worst drop $1,625 | +$7,525, 1.18 a day: 205 real wins, 233 tiny wins, 162 losers, worst drop $1,116 |
| Ten-a-day version: both plus KalpaHalf asked for 30 | +$6,821, 9.36 a day: 4,936 real wins, 9,307 tiny wins, 7,751 losers, worst drop $8,873 | -$7,955, 8.5 a day: 1,428 real wins, 2,770 tiny wins, 2,448 losers, worst drop $11,682 | +$19,655, 7.95 a day: 1,019 real wins, 1,674 tiny wins, 1,347 losers, worst drop $3,095 |
| Both plus KalpaHalf asked for 10 | +$11,606, 6.56 a day: 3,547 real wins, 6,610 tiny wins, 5,264 losers, worst drop $5,025 | -$2,616, 6.86 a day: 1,189 real wins, 2,233 tiny wins, 1,941 losers, worst drop $6,567 | +$14,231, 6.02 a day: 774 real wins, 1,274 tiny wins, 1,009 losers, worst drop $2,770 |
| KalpaHalf asked for 10, alone (the 67% version) | +$18,160, 5.21 a day: 2,804 real wins, 5,559 tiny wins, 3,871 losers, worst drop $4,756 | -$1,679, 5.38 a day: 960 real wins, 1,766 tiny wins, 1,485 losers, worst drop $6,131 | +$11,923, 7.53 a day: 934 real wins, 1,611 tiny wins, 1,282 losers, worst drop $2,133 |

**Plainly: the extra trades cost money in the test. From 2018 to 2024 the ten-a-day version lost $7,794 with a worst drop of $14,138, more than the account; the formula and grid alone made $3,318.** It only earned in 2013, 2014, 2016, 2017, 2020, 2021, 2024, 2025 and 2026. It is for the demo because Akhil asked for the trades. Not for real money.

---
# The third version: dynamic lot everywhere, and the finished rows of the 14 added (for the gold bot's thread)
Demo only. Nothing is removed from the running bot. No live account.
Changed after Akhil's words of 5:43 PM: "I don't said anywhere fixed lot I said dynamic lot". The fixed 0.01 lot was ours. It is gone from every file here.

**What changed against the first version**
- KalpaGold4 (formula and grid): the brain picks 0.5x, 1x or 1.5x of each trade's risk; the risk is 0.50% of equity times the part's share (0.39, 0.48, 1.46, 0.66) and a calm or wild month. Largest order 0.10 lot. The trees are inside the .ex5.
- The grid shares one trade's risk over its orders: 5, then 3, then 1, as many as fit twice that risk.
- KalpaEvery (33 setups of v2.9): the final brain is on and picks the lot, 0.25% risk, largest 0.10.
- KalpaExtra (62 more rules): new bot, same brain as the formula, 0.25% risk, largest 0.10.
- **New in the third version (1 Jan, 7 PM):** two more settings files for KalpaGold4, martingale and the 4x hedge, and in KalpaExtra a no-arbitrage rule (number 61) and vega's opinion on the size. All ten files changed, so take the whole folder, the gate script too (it writes a fifth value).
- To compile KalpaGold4.mq5 yourself, keep Gold4Extras.mqh, KalpaBrain.mqh, Gold4Trees.mqh and Gold4Model.mqh beside it.
- KalpaGold4 and KalpaExtra wait up to 30 seconds for the broker's first answer before they check the account (the fault found at the first install).
- No trade is left out because 0.01 lot is over its budget. It is taken while the whole account stays inside the 2%.
- Each bot counts every gold trade and waiting order of the account in the 2%.

| Bot file | Settings | Chart | Magic numbers |
|---|---|---|---|
| KalpaGold4.ex5 | Gold4_formula_demo.set | its own XAUUSD M5 | 770400 to 770403 |
| KalpaGold4.ex5 | Gold4_grid_demo.set | another XAUUSD M5 | 770500 to 770503 |
| KalpaGold4.ex5 | Gold4_martingale_demo.set | another XAUUSD M5 | 770550 to 770553 |
| KalpaGold4.ex5 | Gold4_hedge4x_demo.set | another XAUUSD M5 | 770560 to 770563 |
| KalpaEvery.ex5 | Every_demo.set | another XAUUSD M5 | 770700 to 770732 |
| KalpaExtra.ex5 | Extra_demo.set | another XAUUSD M5 | 770800 to 770861 |

**Needs on the server**
1. `gold4_gate.py` once a day, written to `MQL5/Files/gold4_gate.csv` (FRED's public files, no key). Without it, or when it is over 5 days old, only the four-hour BUY signals wait.
2. `MQL5/Files/kalpa_market.csv`, the file the running bot's brain reads already. Without it the brain still answers, with those inputs empty.
3. EURUSD, GBPUSD, USDJPY and XAGUSD in Market Watch, and XAUEUR, XAUGBP, XAUJPY if the broker has them (without them the no-arbitrage rule stays silent). As now, as for the running bot.
4. A hedging account and "algo trading" allowed. Logs: gold4_log.csv and kalpa_extra_log.csv in `MQL5/Files`. In each IN line the last words show what the brain said ("brain 0.5x", "1.0x", "1.5x", or why it could not answer, then 1x).
5. The running bot's own 2% limit must count all gold orders too (v2.11 does, A601). If its own grid stays on, two grids run side by side; Akhil asked for ours with the joined formula, so keep both marked apart.

**His stop steps in all four bots:** +0.5R to entry plus costs, +1.5R to +0.5R, +2.5R to +1.5R, from +4R 60% of the best. Only the stop closes a losing trade. KALPA_KILL stops new trades in KalpaGold4 and KalpaExtra.

**SIMULATED, the two new ones, 2018 to 2024, $10,000, without the brain's lot:** martingale +$516, 384 losers, worst drop $470. 4x hedge -$348, 922 losers, worst drop $1,001. They share the 2% with everything else, so they take room from the formula. The hedge never opens when its six parts of 0.01 lot don't fit the 2%.

**SIMULATED with exactly these lots** (gold-brain run 53139715429, $9,777, spread, slippage, night fees and extra costs in)

| | 2013-2017 | 2018-2024 | 2025 to 11 Dec 2026 |
|---|---|---|---|
| Formula | +$2,699, 1,101 orders: 258 real wins, 472 tiny wins, 371 losers, worst drop $593 | +$2,307, 1,630 orders: 397 real wins, 640 tiny wins, 593 losers, worst drop $729 | +$3,826, 351 orders: 117 real wins, 140 tiny wins, 94 losers, worst drop $861 |
| Grid | +$2,644, 2,754 orders: 665 real wins, 1,140 tiny wins, 949 losers, worst drop $721 | +$1,515, 3,593 orders: 871 real wins, 1,404 tiny wins, 1,318 losers, worst drop $884 | +$3,846, 402 orders: 136 real wins, 162 tiny wins, 104 losers, worst drop $861 |
| Formula and grid under one 2% limit | +$3,765, 3,436 orders: 794 real wins, 1,432 tiny wins, 1,210 losers, worst drop $1,244 | +$3,318, 4,681 orders: 1,139 real wins, 1,812 tiny wins, 1,730 losers, worst drop $1,625 | +$7,525, 600 orders: 205 real wins, 233 tiny wins, 162 losers, worst drop $1,116 |
| The running bot's own setups | -$7,397, 5,521 orders: 994 real wins, 2,472 tiny wins, 2,055 losers, worst drop $7,851 | -$12,081, 8,201 orders: 1,491 real wins, 3,603 tiny wins, 3,107 losers, worst drop $12,523 | +$1,942, 3,099 orders: 807 real wins, 1,219 tiny wins, 1,073 losers, worst drop $2,717 |
| Everything | -$25,788, 18,961 orders: 3,191 real wins, 9,056 tiny wins, 6,714 losers, worst drop $26,614 | -$40,448, 26,641 orders: 4,466 real wins, 12,781 tiny wins, 9,394 losers, worst drop $41,571 | +$6,565, 7,443 orders: 1,828 real wins, 3,093 tiny wins, 2,522 losers, worst drop $2,919 |
| All four under one 2% limit | -$28,426, 25,272 orders: 4,454 real wins, 11,733 tiny wins, 9,085 losers, worst drop $30,653 | -$46,308, 35,966 orders: 6,288 real wins, 16,622 tiny wins, 13,056 losers, worst drop $48,070 | +$12,894, 10,182 orders: 2,552 real wins, 4,167 tiny wins, 3,463 losers, worst drop $4,160 |

The same with trades left out when 0.01 lot is over twice the budget (the way the earlier +$2,531 was made):

| | 2013-2017 | 2018-2024 | 2025 to 11 Dec 2026 |
|---|---|---|---|
| Formula | +$2,677, 1,095 orders: 256 real wins, 469 tiny wins, 370 losers, worst drop $593 | +$2,141, 1,610 orders: 393 real wins, 629 tiny wins, 588 losers, worst drop $729 | +$1,498, 166 orders: 55 real wins, 64 tiny wins, 47 losers, worst drop $266 |
| Grid | +$2,622, 2,748 orders: 663 real wins, 1,137 tiny wins, 948 losers, worst drop $721 | +$1,338, 3,571 orders: 866 real wins, 1,392 tiny wins, 1,313 losers, worst drop $932 | +$1,432, 220 orders: 74 real wins, 86 tiny wins, 60 losers, worst drop $266 |
| Formula and grid under one 2% limit | +$3,721, 3,424 orders: 790 real wins, 1,426 tiny wins, 1,208 losers, worst drop $1,244 | +$3,088, 4,655 orders: 1,132 real wins, 1,800 tiny wins, 1,723 losers, worst drop $1,625 | +$2,753, 358 orders: 119 real wins, 142 tiny wins, 97 losers, worst drop $383 |

Lots of the formula's orders, in hundredths of a lot: {'1': 1748, '2': 455, '3': 312, '4': 201, '5': 118, '6': 90, '7': 56, '8': 33, '9': 27, '10': 42}.
**Plainly: the everything version loses more than the whole account in the test, in every period before 2025.** It goes on because Akhil asked for it, on the demo. Its losses and its share of the 2% also take room from the formula, so its own result has to be read by magic number. If the demo's equity matters for anything else, put KalpaEvery and KalpaExtra on a second demo account.
Not proven: the brain's gain over the plain formula is smaller than the luck line. Not simulated: real spreads at the open and weekend gaps beyond the price file.
Not in the everything version yet: 14 chart patterns, harmonic patterns, the 61.8% rule with twin lows, gold against silver, the reel's OTE, fair-value sniper, sniper order block, MSNR's other time frames (6h, 12h sells, 1D, equal highs sweep). Of the 14 rows: Kronos, TabICL, the AI on each trade, the 24-hour forecast and the heatmap only change the size and each needs its own program on the server; the 200 price formulas need the brain trained again with them inside the bot; delta, gamma, theta and parity didn't help and only change the size.
