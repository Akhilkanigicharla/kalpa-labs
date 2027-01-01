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
| The real grid (see real-grid-2027-01-02.md) | +$7,446 | not to be used; the bot's own code decides |

No verdict changes: nothing passes the marks for real money, and relearning against never stays open. More trades count as losers because a trade that is stopped at entry plus $0.50 loses a little after about double costs.

**Not touched:** the 99% and 98% matches (the same bot code on both sides), MetaTrader's run of the formula, the real demo record, banking, the damage test. The 98% of the old grid proved only that both bots had the same fault (A669).

**Still with the old step, not run again yet:** the E8 challenge table, the 14 rows, about 10 trades a day, the older rounds of the 67% version and self-updating. On half-hour trades the step changes about $100 in $2,500; on the formula's wide stops it matters more, so the E8 table comes first.

The weekend relearn of Saturday 7:10 AM still learns with the old step. It is changed after that run, so that nothing moves in the middle of it.
