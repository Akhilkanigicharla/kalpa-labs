# Five loopholes found by Antigravity's side in the gold work, and our answers (A664, 1 January 2027)
Akhil, 1 January, 7:22 PM: "each other need to find the Loop whomes of other work and contribute more to the work I asked to finish". Everything simulated.

1. **The bot and the test differ.** True. The bot rests a part for the day after 2 losers and counts waiting orders among the 15 trades; our Python test didn't. (Its spread limit of $1.20 is never reached in the test, whose widest spread is $0.60.) Both are now in the test as a second set of lines (`one_bot.py`, lines RULES). Result below.
2. **A fair comparison needs our numbers without the lot brain.** True. The formula with every lot the same, 2018 to 2024: 1,631 orders, 594 losers, +$1,588, worst drop $812 (with the brain: 1,630, 593, +$2,307, $729). Its grid: 3,456, 1,268, +$1,730, $772 (with the brain +$1,515, $884). The whole bot without it: below.
3. **Only the formula and its grid had rules on paper.** True. Rule sheets for the other parts are in gold-bot/one-bot-2027-01-04/rules/.
4. **The weekend relearn's marks were too loose.** True for the half-hour brain; a mark was added, see weekend-relearn-2027-01-02.md. The pair for Monday meets it.
5. **A wrong count.** Our luck line counted about 650 tries by hand. The learning loop's own count by the end of 31 December is 27,159 rules (24,157 was the count earlier that day). Those are mostly small mined rules, not versions of this bot, but taken together the luck line is t 4.1, not 3.0. No version passes either one, so no verdict changes.

## Result of 1 and 2 (run 53162636250), simulated, $9,777, all costs
Orders: real wins, tiny wins, losers, dollars, worst drop.

**With the bot's own day rules** (a part rests after 2 losers, waiting orders count):

| Version | 2013 to 2021 | 2022 to 2024 | 2018 to 2024 | 2025 to 2026 |
|---|---|---|---|---|
| Formula alone | 2,026: 489, 821, 716, +$4,736, $593 | 705: 166, 291, 248, +$270, $729 | 1,630: 397, 640, 593, +$2,307, $729 | 351: 117, 140, 94, +$3,826, $861 |
| Formula and grid | 6,120: 1,486, 2,407, 2,227, +$6,511, $1,319 | 1,919: 428, 785, 706, +$491, $1,610 | 4,653: 1,133, 1,796, 1,724, +$3,187, $1,610 | 593: 196, 240, 157, +$6,844, $1,447 |
| 1 everything on | 33,648: 5,997, 15,902, 11,749, -$31,124, $33,188 | 11,472: 2,081, 5,333, 4,058, -$14,621, $14,962 | 26,543: 4,786, 12,522, 9,235, -$28,231, $28,849 | 7,445: 1,832, 3,088, 2,525, +$9,616, $3,182 |
| 2 the brain picks the parts | 5,484: 1,231, 2,460, 1,793, +$2,994, $1,963 | 578: 103, 318, 157, -$550, $802 | 1,465: 298, 693, 474, -$1,121, $1,345 | 2,345: 584, 1,100, 661, +$2,463, $3,313 |
| 3 the brain picks, the formula always on | 6,913: 1,584, 3,042, 2,287, +$6,503, $1,991 | 1,225: 257, 585, 383, +$101, $1,063 | 2,851: 631, 1,241, 979, +$1,436, $1,299 | 2,469: 636, 1,123, 710, +$3,537, $4,095 |

**Every lot the same, no lot brain:**

| Version | 2013 to 2021 | 2022 to 2024 | 2018 to 2024 | 2025 to 2026 |
|---|---|---|---|---|
| Formula alone | 2,029: 489, 823, 717, +$3,045, $744 | 705: 167, 290, 248, +$346, $812 | 1,631: 398, 639, 594, +$1,588, $812 | 351: 117, 140, 94, +$3,734, $861 |
| Formula and grid | 6,167: 1,501, 2,443, 2,223, +$5,313, $1,344 | 1,874: 434, 753, 687, +$784, $1,500 | 4,625: 1,139, 1,771, 1,715, +$2,739, $1,500 | 583: 194, 231, 158, +$6,760, $1,447 |
| 1 everything on | 33,745: 6,005, 15,957, 11,783, -$53,320, $53,627 | 11,411: 2,093, 5,239, 4,079, -$23,162, $23,229 | 26,524: 4,810, 12,394, 9,320, -$46,497, $47,314 | 7,369: 1,810, 3,077, 2,482, +$6,722, $3,525 |
| 2 the brain picks the parts | 4,512: 1,034, 2,003, 1,475, +$2,338, $1,905 | 435: 90, 222, 123, +$9, $558 | 923: 212, 409, 302, -$384, $1,042 | 1,761: 422, 809, 530, +$3,806, $2,805 |
| 3 the brain picks, the formula always on | 6,060: 1,403, 2,625, 2,032, +$4,082, $2,129 | 1,068: 233, 489, 346, +$247, $874 | 2,343: 545, 972, 826, +$940, $1,046 | 1,922: 483, 858, 581, +$5,265, $3,022 |

**Both:**

| Version | 2013 to 2021 | 2022 to 2024 | 2018 to 2024 | 2025 to 2026 |
|---|---|---|---|---|
| Formula alone | 2,029: 489, 823, 717, +$3,045, $744 | 705: 167, 290, 248, +$346, $812 | 1,631: 398, 639, 594, +$1,588, $812 | 351: 117, 140, 94, +$3,734, $861 |
| Formula and grid | 6,143: 1,494, 2,435, 2,214, +$5,331, $1,331 | 1,874: 434, 753, 687, +$784, $1,500 | 4,626: 1,139, 1,778, 1,709, +$2,752, $1,500 | 583: 194, 231, 158, +$6,760, $1,447 |
| 1 everything on | 33,315: 5,979, 15,754, 11,582, -$51,177, $51,521 | 11,351: 2,097, 5,232, 4,022, -$22,271, $22,575 | 26,286: 4,801, 12,299, 9,186, -$44,995, $45,824 | 7,366: 1,802, 3,086, 2,478, +$6,632, $3,608 |
| 2 the brain picks the parts | 4,498: 1,025, 1,998, 1,475, +$2,182, $1,905 | 435: 90, 222, 123, +$9, $558 | 923: 212, 409, 302, -$384, $1,042 | 1,760: 421, 809, 530, +$3,799, $2,805 |
| 3 the brain picks, the formula always on | 6,057: 1,400, 2,625, 2,032, +$4,131, $2,129 | 1,068: 233, 489, 346, +$247, $874 | 2,343: 545, 972, 826, +$940, $1,046 | 1,921: 482, 858, 581, +$5,258, $3,022 |

**The bot's day rules change almost nothing:** the formula not at all (its parts rarely trade twice a day), everything on loses $28,231 instead of $29,565. **The lot brain adds** $719 to the formula and $481 to the picked version in 2018 to 2024, but in 2022 to 2024 both are a little better without it (+$76 and +$146). So the brain's lots have not helped in the newest unseen years before 2025.

## More faults, found while the rule sheets were written from the code (same evening)
Fixed in the one final bot (and, where the file is shared, in KalpaExtra):
- **Its setups would have stopped for good at a balance of $10,850.** The running bot's setups carry that profit target from a funded-account setting. In the final bot it is now $30,000, the most the code's own check allows. The bot that runs on the demo has the same $10,850 in its settings; changing that needs Akhil's yes.
- On a funded account the setups did not know the firm's "no buy and sell at once" and its lowest balance. They are now off when the first is set, and wait when there is no room above the second. (The E8 settings have only the formula on, so they were safe.)
- Two trades of one setup shared one "looked at this bar" mark: the second could miss its own exit.
- Rule 5 never looked at its first minute; rule 43 was an hour off for yesterday's price in the clock-change weeks; rule 61 had an exit its test doesn't have; the rules waited for 260 daily bars where a 50-day average needs 301.
- A hedge's third order wasn't counted beforehand, so a busy day could reach 16 trades.
Left as they are, because the running bot has them too and the final bot must first prove equal to it: setup 31 skips stops under $1.50 that its test takes; setup 32 counts only the signals it sees while flat.

## The whole bot's own code with formula, grid, martingale, hedge and rules all on (run 53158986108), simulated from 2009 with $9,777
**The account ends at $75 before 2018.** 2013 to 2017: 4,511 orders, 1,765 losers, -$1,229; after that no order fits the 2% limit any more. Formula alone from the same start: 2018 to 2024 +$4,476 with 592 losers; formula and grid +$6,494 with 2,333 losers and a worst drop of $2,457. (Dollars are bigger than in the Python test because the lot grows with the account from 2009.)
