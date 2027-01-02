# A670, 2 January 2027: two faults in our own tests, and every figure they change

Found because the bot's own code and the Python test gave the real grid different dollars (A669). Every grid of both was set side by side, order by order (`ea/mql_check/grid_gap.py`, runs 53204210711 and 53210516326). Everything here is simulated.

## Which test was wrong: both, each in one thing

1. **The bot's-own-code check walked each minute in 4 prices** (open, one end, the other end, close). A grid's next order goes in at the market when the one before is covered, so it was nearly always sent at the minute's very best price: $0.44 an ounce too dear for the second order, $2.09 for the fifth (2018 to 2024). Now it walks in small steps while a trade is open (`KALPA_FINE`); 8 and 24 steps give the same (+$6,463 and +$6,400). **MetaTrader's tester in "1 minute OHLC" has the same fault**, so the new grid has to be run there on real ticks. A trade with its stop and goal at the broker isn't touched: the formula gives +$2,694 and +$2,652.
2. **The Python tests locked too much at his first stop step.** At half the risk ahead they moved the stop to entry plus 5% of the risk, or plus $0.50 where that is more (the old EA's rule). He said breakeven plus costs, and the new bots lock $0.50. With a stop $86 away that is $4.30 against $0.50. Put right with `KALPA_FIRST_STEP=cost`.

Not the cause: lot growth (the account was held at $9,777 in both), costs, and signals blocked by the 2% limit.

With both put right, same costs: the formula 2018 to 2024 +$2,754 in Python and +$2,652 in the bot's code. The grid +$8,490 and +$6,463; 2025 to 2026 +$8,093 and +$7,996. Of the orders with the same lot and the same exit, 2,393 made $5,599 and $5,053. The rest of the gap is different lots on 617 orders (the brain's answer near one of its limits) and some 200 orders that only one side has, a few of them large. **The bot's own code is the one to go by: it is what trades.**

## Figures he was given that change (2018 to 2024 unless it says otherwise)

| | given | corrected |
|---|---|---|
| Formula alone | +$2,307, 593 losers, worst drop $729 | +$2,033, 673 losers, worst drop $873 |
| Formula alone, 2022 to 2024 | +$270 | +$285 |
| Formula alone, 2025 to 2026 | +$3,826, 94 losers, $861 | +$4,067, 116 losers, $798 |
| Everything on | -$29,565, 9,381 losers | -$29,989, 9,478 losers |
| The brain picks the parts, formula always on | +$1,421, 982 losers, $1,314 | +$1,476, 1,080 losers, $1,477 |
| The same, 2025 to 2026 | +$3,603, 709 losers, $4,028 | +$3,877, 739 losers, $4,237 |
| Lot brain, weekly against never | +$2,396 (593) against +$2,118 (590); weekly ahead in 35.5% of redraws | +$2,099 (669) against +$1,719 (669); ahead in 65% |
| Half hours, weekly against never | +$1,853 (3,535) against +$11,997 (3,580); 9.9% | +$1,976 (3,537) against +$12,074 (3,591); 9.9% |
| The 67% version, 2022 to 2024 | -$2,479, 1,474 losers | -$2,377, 1,475 losers |
| The same, resting by the rule | +$1,035, 656 losers | +$1,587, 700 losers |
| The old grid beside the formula | +$1,515, 1,318 losers | +$2,025, 1,433 losers |
| About 10 trades a day, the chosen version (8.6 a day) | -$7,794, 5,678 losers, $14,138 | -$7,167, 5,891 losers, $13,276 |
| The same, 2022 to 2024 | -$7,955, 2,448 losers | -$6,976, 2,523 losers |
| The same, 2025 to 2026 | +$19,655, 1,347 losers | +$19,295, 1,449 losers |
| The real grid by itself, Python, 5 orders, 1% | +$7,446, 1,226 losers, $1,951 (taken back) | +$7,128, 1,359 losers, $2,066; the bot's own code decides, next table |
| The same, 2025 to 2026 | +$6,986, 214 losers (taken back) | +$7,881, 240 losers |
| Formula alone in the bot's own code, account growing since 2009, normal costs | +$4,476, 592 losers, $1,247 | stands; not comparable with +$2,033, where the account does not grow and costs are doubled |
| Formula with the real grid (5 orders, 1%), same test | +$4,065, 2,039 losers, $4,674 (taken back) | +$19,735, 1,816 losers, $6,563. Lots grow with the account, so this flatters: use the table below |
| E8 Pro challenge, formula, normal risk | 36% of starts passed, 0.2% broke a limit, 64% still running | 34.8% passed, 1.2% broke, 64.0% still running |
| E8 Pro, formula, double risk | see the earlier table | 63.4% passed, 10.4% broke, 26.3% still running |

**The bot's own code, small price steps, the account held at $9,777, about double costs (run 53211240152).** These are the figures to compare with each other: orders, losers, dollars, worst drop.

| | 2018 to 2024 | 2022 to 2024 | 2025 to 2026 | 2026 |
|---|---|---|---|---|
| Formula alone | 1,628, 725, +$1,919, $851 | 705, 311, -$21, $851 | 351, 125, +$4,052, $803 | 144, 49, +$2,122, $803 |
| With a real grid: up to 3 orders, one at risk, 0.5% | 4,448, 2,058, +$4,668, $2,349 | 1,955, 908, +$33, $2,349 | 643, 247, +$5,461, $796 | 210, 69, +$2,435, $796 |
| With a real grid: up to 5 orders, one at risk, 0.5% | 4,915, 2,235, +$5,611, $2,411 | 2,164, 983, -$160, $2,411 | 699, 272, +$5,530, $911 | 227, 77, +$2,412, $911 |
| The demo as it runs now (formula and its copy) | 4,731, 2,176, +$2,737, $1,644 | 1,940, 899, +$389, $1,644 | 589, 244, +$6,918, $1,522 | 199, 80, +$3,348, $1,522 |

The grid of 3 by itself made +$3,077 in 2018 to 2024, but without its best 1% of orders it loses $2,554, and in 2022 to 2024 it made $79. It is not proven. Its worst grid lost $72.40 where $49 was planned: gold opened 11 dollars past the stop on Monday 9 October 2023. The worst copy on the demo's present settings lost $174.

No verdict changes: nothing passes the marks for real money, and relearning against never stays open. More trades count as losers because a trade that is stopped at entry plus $0.50 loses a little after about double costs.

**MetaTrader agrees** once its missing four-hour buys are left out on all sides; the table is in real-grid-2027-01-02.md.

**Not touched:** the 99% and 98% matches (the same bot code on both sides), MetaTrader's run of the formula, the real demo record, banking, the damage test. The 98% of the old grid proved only that both bots had the same fault (A669).

**Run again with the same verdict (run 53216926335):** the ten self-updating lines (2022 to 2024: as it is -$2,479 becomes -$2,377; every month +$288 becomes +$257; resting while the alarm is on +$1,035 becomes +$1,587; the others move by less than $220) and about 10 trades a day, in the table. **The 14 rows, run again with their trades made anew (run 53238141810):** the formula alone +$1,337 becomes +$1,189 (657 losers, drop $811). One verdict changes: the two Quasimodo sells that helped no longer do. No row passes. Table in fourteen-2027-01-01.md.

The weekend relearn of Saturday (8:01 AM) still learned with the old step; the one of 8:46 AM (run 53240547187) and all later ones learn with the right one.
