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

## 4. Changed after the attack of Antigravity's bridge (11 PM IST, written before the result of the new condition)
The attack (rest-and-bank-attack.md) ran the bot's own code and was right on every point that matters.
- **No valid file now means rest.** Before, a missing, damaged or refused file let the part trade at normal size, and the order to rest was lost with the file. Only a valid file that says "trade" switches it on.
- **A yes counts for one week,** the week of the Monday the file was made for. If the weekend job stops working, the part rests from the next Monday on.
- **Two conditions in place of one:** in the last 13 weeks, on half hours it had not seen, the weekly renewed brain must rank at 0.51 or more **and its picks must have made more than zero after all costs**. A brain that picks nothing rests. Reason: over 2022 to 2024 the ranking was 0.515, above the limit, and the part still lost $2,479.
- **The test of the second condition** (research/rest_rule.py, one try more): the same line 0 of A660, resting in every month in which either condition fails for the 92 days before (ended at least 10 days earlier). It is kept whatever 2022 to 2024 says, because it can only make the part rest more. 2022 to 2024 has been looked at many times and proves nothing by itself.
- **How sure is a ranking of 13 weeks?** The same script draws the weeks again and prints the usual error, so that nobody takes 0.51 for a sure sign of skill.
- **Banking:** a refused close is tried again for an hour while the trade is still in profit; the message names what the open losing trades stand at; after a move to another machine the running bot sets its next target above the balance and closes nothing, as KalpaOne already did.
- Shown beside the two ways: a target that counts only when the balance less open losses has reached it.
