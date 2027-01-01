# Five loopholes found by Antigravity's side in the gold work, and our answers (A664, 1 January 2027)
Akhil, 1 January, 7:22 PM: "each other need to find the Loop whomes of other work and contribute more to the work I asked to finish". Everything simulated.

1. **The bot and the test differ.** True. The bot rests a part for the day after 2 losers and counts waiting orders among the 15 trades; our Python test didn't. (Its spread limit of $1.20 is never reached in the test, whose widest spread is $0.60.) Both are now in the test as a second set of lines (`one_bot.py`, lines RULES). Result below.
2. **A fair comparison needs our numbers without the lot brain.** True. The formula with every lot the same, 2018 to 2024: 1,631 orders, 594 losers, +$1,588, worst drop $812 (with the brain: 1,630, 593, +$2,307, $729). Its grid: 3,456, 1,268, +$1,730, $772 (with the brain +$1,515, $884). The whole bot without it: below.
3. **Only the formula and its grid had rules on paper.** True. Rule sheets for the other parts are in gold-bot/one-bot-2027-01-04/rules/.
4. **The weekend relearn's marks were too loose.** True for the half-hour brain; a mark was added, see weekend-relearn-2027-01-02.md. The pair for Monday meets it.
5. **A wrong count.** Our luck line counted about 650 tries by hand. The learning loop's own count by the end of 31 December is 27,159 rules (24,157 was the count earlier that day). Those are mostly small mined rules, not versions of this bot, but taken together the luck line is t 4.1, not 3.0. No version passes either one, so no verdict changes.

## More faults, found while the rule sheets were written from the code (same evening)
Fixed in the one final bot (and, where the file is shared, in KalpaExtra):
- **It would have closed everything and stopped for good at a balance of $10,850.** The running bot's setups carry that profit target from a funded-account setting. In the final bot it is now $30,000, the most the code's own check allows. The bot that runs on the demo has the same $10,850 in its settings; changing that needs Akhil's yes.
- On a funded account the setups did not know the firm's "no buy and sell at once" and its lowest balance. They are now off when the first is set, and wait when there is no room above the second. (The E8 settings have only the formula on, so they were safe.)
- Two trades of one setup shared one "looked at this bar" mark: the second could miss its own exit.
- Rule 5 never looked at its first minute; rule 43 was an hour off for yesterday's price in the clock-change weeks; rule 61 had an exit its test doesn't have; the rules waited for 260 daily bars where a 50-day average needs 301.
- A hedge's third order wasn't counted beforehand, so a busy day could reach 16 trades.
Left as they are, because the running bot has them too and the final bot must first prove equal to it: setup 31 skips stops under $1.50 that its test takes; setup 32 counts only the signals it sees while flat.

## The whole bot's own code with formula, grid, martingale, hedge and rules all on (run 53158986108), simulated from 2009 with $9,777
**The account ends at $75 before 2018.** 2013 to 2017: 4,511 orders, 1,765 losers, -$1,229; after that no order fits the 2% limit any more. Formula alone from the same start: 2018 to 2024 +$4,476 with 592 losers; formula and grid +$6,494 with 2,333 losers and a worst drop of $2,457. (Dollars are bigger than in the Python test because the lot grows with the account from 2009.)
