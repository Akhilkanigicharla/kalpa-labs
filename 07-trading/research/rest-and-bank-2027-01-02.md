# The brain rests its half-hour part by itself, and a profit target never stops the bot (A666, written 1 January 2027, 10:15 PM IST, before any result of this note)
Akhil, 1 January, 9:59 PM IST: "That's what brain needs to right do both", then his pick "Both of these": 1. the target banks the profit at $10,850 and the bot carries on by itself; 2. the brain itself rests the half-hour part when it is off form and trades it when it has skill, with no question to him. This replaces his "Keep it trading" of a minute before. Demo only.

## 1. Rest or trade: an absolute skill test
- **The rule:** every weekend, the half-hour brain renewed each week is asked about the last 13 weeks, which it never saw when it answered. Its ranking over every half hour is 0.5 with no skill. **Under 0.51 it rests until a later weekend is at 0.51 or more. At 0.51 or more it trades, at the normal size.** No number at all counts as no skill.
- **When it was written, in full:** the 0.51 stood in self-update-2027-01-02.md before that test's own result and is unchanged. But 23 minutes earlier another test (A658) had already shown this brain's ranking year by year: 0.52 to 0.575 up to 2018, 0.493 to 0.532 since. So the limit was chosen with the fading years seen, and **2022 to 2024 is no clean proof of it**. In that plan 0.51 meant half the lot; resting became the bot's way after resting had come out best. Resting was the best of ten lines there (2022 to 2024 +$1,035 with 656 losers, half the lot -$1,261 with 1,629), so part of that may be luck; it didn't pass the marks for real money.
- It is a test of the brain alone, not of new against old. ~~With no readable new file the last decision stands.~~ Replaced below.
- **In the log:** `HALF-HOUR PART RESTS` or `HALF-HOUR PART TRADES` with the ranking and the week, at every start and every switch. Open trades keep their stops.
- Resting is not skipping a trade of a working part: the whole part is off for the week.

## 2. Old or new brain: the comparison mark is replaced
Antigravity's bridge showed that the mark of 9:35 PM (at most 0.03R worse) was set after the results, is smaller than what a change of price source does (0.04R), and compares two losers. New mark, **also written after both results were known, so it proves nothing about them:** the 13 weeks are drawn again 10,000 times; the old brain stays only when at least 95% of the draws say that the new one's picks do worse. A new brain that picks nothing misses the mark (before, it stopped the whole job with an error). This mark only chooses between two brains; whether either may trade is rule 1. Still owed: that mark tried on old quarter ends, 2013 to 2021.

## 3. The target
- **Trigger:** the account's balance (closed trades only) reaches the target, $10,850. The next target is $850 higher, and so on.
- **As he asked:** the bot closes its own trades that are in profit after costs, leaves every losing trade to its stop, writes it in the log, and goes on trading. It never stops.
- **The other way, shown beside it:** nothing is closed; the target only moves up and the stop steps keep running. Closing early cuts the trades that could still run, so the two are compared.
- **Compared on** the one bot's own code over every 1-minute price since 2009, $9,777, all limits on: the formula alone, and the formula with its grid; no target, both ways, and the old way (stopped for good at $10,850). Four tries more for the count.
- **What goes on the demo:** the first way, because he asked for it, whatever the test says: it is his choice. What it costs is shown in dollars.
- A funded account's challenge must stop at its target, so there it stays as it is (bank off).

## 4. Changed after the attack of Antigravity's bridge (before 10:25 PM IST, written before the result of the new condition)
The attack (rest-and-bank-attack.md) ran the bot's own code and was right on every point that matters.
- **No valid file now means rest.** Before, a missing, damaged or refused file let the part trade at normal size, and the order to rest was lost with the file. Only a valid file that says "trade" switches it on.
- **A yes counts for one week,** the week of the Monday the file was made for. If the weekend job stops working, the part rests from the next Monday on.
- **Two conditions in place of one:** in the last 13 weeks, on half hours it had not seen, the weekly renewed brain must rank at 0.51 or more **and its picks must have made more than zero after all costs**. A brain that picks nothing rests. Reason: over 2022 to 2024 the ranking was 0.515, above the limit, and the part still lost $2,479.
- **The test of the second condition** (research/rest_rule.py, one try more): the same line 0 of A660, resting in every month in which either condition fails for the 92 days before (ended at least 10 days earlier). It is kept whatever 2022 to 2024 says, because it can only make the part rest more. 2022 to 2024 has been looked at many times and proves nothing by itself.
- **How sure is a ranking of 13 weeks?** The same script draws the weeks again and prints the usual error, so that nobody takes 0.51 for a sure sign of skill.
- **Banking:** a refused close is tried again for an hour while the trade is still in profit; the message names what the open losing trades stand at; after a move to another machine the running bot sets its next target above the balance and closes nothing, as KalpaOne already did.
- Shown beside the two ways: a target that counts only when the balance less open losses has reached it.

## Result of part 1 and 4 (run 53169043071, before 10:25 PM IST), simulated, $9,777, all costs
Orders / losers / dollars / worst drop. Months of rest in 2022 to 2024: 18 of 36 by ranking alone, 28 of 36 by both.

| Line | 2013 to 2021 | 2022 to 2024 | 2018 to 2024 | 2025 to 2026 |
|---|---|---|---|---|
| never rests | 12,165 / 3,885 / +$18,149 / $4,618 | 4,155 / 1,474 / -$2,479 / $6,651 | 10,396 / 3,534 / +$2,310 / $7,680 | 3,967 / 1,280 / +$14,756 / $1,973 |
| rests under 0.51 | 8,712 / 2,836 / +$13,460 / $3,049 | 1,847 / 656 / +$1,035 / $2,329 | 5,619 / 1,919 / +$4,866 / $2,821 | 2,309 / 793 / +$6,209 / $1,889 |
| rests under 0.51 or when its picks made nothing (in the bot) | 5,997 / 1,905 / +$6,873 / $4,556 | 892 / 320 / -$173 / $2,119 | 3,491 / 1,197 / +$672 / $4,067 | 1,972 / 663 / +$7,258 / $1,638 |

- **The second condition did not help.** It trades less and made less than the ranking alone in 2013 to 2021 and in 2022 to 2024. It stays in, as written before the result: it is the careful side, and for Monday both say rest. Taking it out now because the other line looks better would be choosing after the result.
- **The ranking of 13 weeks is a weak sign.** Drawn again by weeks, its usual error is 0.034 (0.019 to 0.055). A brain with no skill reaches 0.51 about four times in ten. So "it trades" will never mean "it has proven skill", only that nothing speaks against it at the moment.
- No line passes the marks for real money.

## Checks of the switch and the bank (simulated, the bots' own code, February 2020 to October 2021)
- Six kinds of weekend file, in KalpaHalf and in KalpaOne: only a good file for this week that says "trade" let the part trade (3,406 trades). No skill, no profit, too old, no seal, no file: 0 trades each.
- Banking with a low target for the test: the two trades that were in profit closed early, no losing trade was closed by the bot, the same 458 trades after 40 sudden restarts, and every refused close was done on a later try in 12 runs with a broker that refuses most closes.

## Result of part 3 (run 53167700743), simulated, the one bot's own code from 2009, $9,777, its limits on
Orders / losers / dollars / worst drop. The lot grows with the balance, so these dollars are larger than in our own test.

| Parts | At the target | 2013 to 2021 | 2022 to 2024 | 2018 to 2024 | 2025 to 2026 |
|---|---|---|---|---|---|
| formula | no target | 2,021 / 700 / +$7,209 / $881 | 705 / 260 / +$805 / $1,247 | 1,628 / 592 / +$4,476 / $1,247 | 411 / 116 / +$6,470 / $1,024 |
| formula | stopped for good at the first target (2013-04-15) | 63 / 25 / +$720 / $295 | no trade | no trade | no trade |
| formula | banks, closes its trades in profit | 2,024 / 699 / +$7,519 / $891 | 709 / 261 / +$821 / $1,264 | 1,633 / 594 / +$4,600 / $1,264 | 414 / 115 / +$7,018 / $686 |
| formula | banks, closes nothing | 2,021 / 700 / +$7,209 / $881 | 705 / 260 / +$805 / $1,247 | 1,628 / 592 / +$4,476 / $1,247 | 411 / 116 / +$6,470 / $1,024 |
| formula and grid | no target | 6,941 / 2,758 / +$9,331 / $1,362 | 2,546 / 1,040 / +$1,902 / $2,457 | 5,771 / 2,333 / +$6,494 / $2,457 | 1,001 / 350 / +$13,568 / $1,434 |
| formula and grid | stopped for good at the first target (2011-12-20) | no trade | no trade | no trade | no trade |
| formula and grid | banks, closes its trades in profit | 7,004 / 2,763 / +$10,292 / $1,426 | 2,588 / 1,062 / +$1,651 / $2,531 | 5,856 / 2,364 / +$6,862 / $2,531 | 1,052 / 368 / +$14,308 / $1,570 |
| formula and grid | banks, closes nothing | 6,941 / 2,758 / +$9,331 / $1,362 | 2,546 / 1,040 / +$1,902 / $2,457 | 5,771 / 2,333 / +$6,494 / $2,457 | 1,001 / 350 / +$13,568 / $1,434 |

- **Stopping for good was the real loss:** with the old way the formula trades until April 2013 and never again; with its grid it stops in December 2011.
- **Banking and carrying on costs next to nothing and earns next to nothing.** The formula: 2022 to 2024 +$821 with banking, +$805 without. With the grid: +$1,651 against +$1,902, 2018 to 2024 +$6,862 against +$6,494. The differences are far inside chance.
- **The bot closed no losing trade in any line.** A fourth way, that banks only when the balance less the open losses is at the target, gave exactly the same trades and dollars as banking on the balance (run 53170000329), so the simpler one stays.
- His way goes in: bank the winners, leave the losers, carry on.
