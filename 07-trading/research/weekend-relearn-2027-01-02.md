# The weekend relearn (A661, written 1 January 2027 before its first run)
Akhil, 5 December 2026: "it will update itself to market when market is closed". 1 January 2027, 8:04 PM: "I think we discussed it relarns weekend when the market is down". It is his standing rule for every gold bot. It had never reached a bot.

## What happens every weekend, on a free cloud machine, after Friday's close
1. **Prices to Friday's close.** The broker's own 1-minute prices when they are there; otherwise our public OANDA file and, for the days it doesn't reach, gold futures moved onto the spot price through the demo's real fills. Yields, dollar, fear index from their public source.
2. **Two brains learn again from zero.** The lot brain (formula, grid, every setup) and the half-hour brain. A half hour counts half as much for every 3 years of age, unless the test of A660 chooses another pace.
3. **Its own trades.** Every closed demo trade with a known stop goes into the lot brain's lessons, with the weight of five simulated ones. It is the real record: winners and losers as they came.
4. **Old against new, before anything is swapped.** Four marks, all of them needed:
   - the bot's own reader gives the same answers as the training program (gap under 0.000001), and no number is missing;
   - the new brain still agrees with the old one in the main (rank correlation of at least 0.6 over the last 13 weeks);
   - learning every weekend was not worse than not learning: over the last 13 weeks, a brain renewed each weekend ranks the next week's trades no more than 0.01 (half-hour) or 0.03 (lot) below one that was left as it was 13 weeks ago. Each week is judged by brains that never saw it;
   - the number of half hours it would trade stays between half and double the old one's.
   One mark missed: the old brain stays, and the log says which one.
5. **Drift alarm.** When even the weekly brain's ranking over the last 13 weeks is under 0.51 (half-hour) or not above zero (lot), the file carries an alarm: the half-hour part trades half the lot, the lot brain gives every trade the normal size, until a later weekend is better.
6. **A log in plain words:** what it learned from, which dates, old against new, which one was kept. The last files stay, to go back to.

A swap is never a promise of profit: these marks keep a broken or strange brain out. Whether relearning helps at all is the question of A660.

## First run, 1 January 2027, 8:23 PM IST (run 53153809836)
Market closed since 31 December. Lessons are simulated trades, apart from the 44 demo trades.

| | The lot brain | The half-hour brain |
|---|---|---|
| Learned from | 30,235 trades, 12 January 2009 to 30 December 2026: 4,116 of the formula, 26,075 of the other setups, 44 real demo trades (12 won, 32 lost) counted five times | 413,944 half-hour moments, 22 January 2009 to 22 December 2026 |
| Prices | the second source to 11 December, then gold futures moved to the spot price up to 31 December (the broker's own prices weren't there yet); setups' trades end on 11 December | the same |
| Last 13 weeks, renewed each weekend | ranks trades at 0.129 (0 is no skill) | ranks at 0.485 (0.5 is no skill), its picks made -0.055R each |
| Last 13 weeks, left as it was | 0.113 | 0.486, -0.004R each |
| Agrees with the old brain | 0.82 | 0.94 |
| Kept | the new one, all marks met | the new one, all marks met |
| Drift alarm | off | **on: it had no skill in the last 13 weeks, so it trades at half size** |

Said plainly: renewing helped the lot brain a little and did not help the half-hour brain. The marks keep a broken brain out; they don't make a good one.

## Second run, 1 January 2027, 9:07 PM IST, on the broker's own prices (run 53159296482): the pair for Monday
The demo broker's own 1-minute gold prices and hourly EURUSD, USDJPY and silver now stand in for gold futures after 11 December. In the 67,586 minutes that both sources have, the broker is usually between $0.32 under and $0.04 over the public file, middle $0.13 under.

| | The lot brain | The half-hour brain |
|---|---|---|
| Learned from | 30,234 trades, 12 January 2009 to 30 December 2026: 4,115 of the formula, 26,075 of the other setups, 44 real demo trades (12 won, 32 lost) counted five times | 414,362 half-hour moments, 22 January 2009 to 30 December 2026 |
| Last 13 weeks, renewed each weekend | ranks trades at 0.121 (0 is no skill) | ranks at 0.495 (0.5 is no skill), its picks made -0.014R each |
| Last 13 weeks, left as it was | 0.107 | 0.487, -0.003R each |
| Agrees with the brain before | 0.94 | 0.97 |
| Kept | the new one, all marks met | the new one, all marks met |
| Drift alarm | off | **on: half size** |

The bot's own reader took both files. The 32 losers and 12 winners are the real demo trades with a known stop; the demo's whole record is 47 closed, 15 won, 32 lost, -$222.74.

## A tighter mark, added after the first two runs (1 January 2027, 9:35 PM IST)
Antigravity's side asked whether the marks are too loose: the first run kept a half-hour brain whose own picks did worse (-0.055R a trade against -0.004R). They were: the marks looked at the ranking only. **This mark was added after both results were seen**, so it is no proof of anything, only a better guard.
- New, for the half-hour brain: over the last 13 weeks the picks of the brain renewed each weekend made no more than 0.03R a trade less than those of the brain left alone. 0.03R is about one standard error of some 1,200 picks, so a smaller gap is noise.
- **First run:** 0.051R worse, so it would have missed this mark and the old brain would have stayed. **Second run, on the broker's prices:** 0.012R worse (-0.014 against -0.003), ranking better (0.495 against 0.487); it meets the new mark too. So the pair for Monday doesn't change because of it.
- **Half the lot or rest?** In A660 resting while the alarm is on did best (2022 to 2024 +$1,035 with 656 losers; half the lot -$1,261 with 1,629). It is one of ten lines and takes away most of his trades a day, so it is a switch (`InpAlarmRest`, off) and his choice.
- The lot brain has no such mark: it takes no trades of its own.

## Changed at 10:15 PM IST (A665, A666)
- The mark above is replaced and the half-hour part now rests by an absolute skill test: rest-and-bank-2027-01-02.md. The choice is no longer Akhil's each time: "Both of these" gave it to the brain.
- A brain that picks nothing now misses the mark; before, it stopped the whole job with an error.
- **Every brain file now ends with a seal** over all of it, and the bot checks the file's length, the seal and every link of every tree before it uses it. Before, a damaged file could pass, and then stop the bot or send it round for ever: of 151 damaged or made-up copies of the lot brain's file, the old reader crashed or hung on 44. The new one refused or read safely all 302 copies of both files (ea/mql_check/damage_check.py). Files without a seal, such as the first three pairs, are refused, and the brain compiled into the bot goes on.

## Trial of the mark on old quarters (A667). Written before the result, 1 January 2027, before 11:15 PM IST
Asked by the attack of 1 January. The mark assumes that a renewed brain which did worse last quarter will also do worse next quarter. Saved answers can test that without learning again: line 0 of A660 (learned once at the start of each quarter, then left alone) against line 1 (learned again every month). It is a stand-in: the weekend job learns every week and its old brain is 13 weeks old.

- **The count:** at each quarter end of 2013 to 2021, does the mark say "keep the old one", and is the renewed brain then really worse a trade in the next quarter?
- **The decision:** the mark fires 8 times or more and is right in half of them or fewer: it goes. Fewer than 8 times: too few to judge, it stays only as a guard against a broken brain. Right more often than half: it stays.
- 2022 to 2024 is looked at once, in the same run, and decides nothing.
- It counts as one try. It changes no trade for Monday: the half-hour part rests anyway.

### Result (run 53171403199), simulated
| Years | Quarter ends | The mark fired | Right in the next quarter | The old 0.03R mark | The renewed brain did worse in the next quarter, mark or no mark |
|---|---|---|---|---|---|
| 2013 to 2021 | 35 | 4 | 2 | 19 times, right 11 | 25 of 35 |
| 2022 to 2024 (decides nothing) | 12 | 0 | 0 | 5 times, right 3 | 6 of 12 |

- **Decision by the rule above:** it fired fewer than 8 times, so it can't be judged. It stays only as a guard against a broken brain, not as proof that a new brain is better.
- **Last quarter says nothing about the next one:** the rank link is -0.37 in 2013 to 2021 and +0.24 in 2022 to 2024. The attack was right to doubt the mark.
- **What else it shows:** the brain renewed every month did worse a trade than the one left alone for the quarter in 25 of 35 quarters of 2013 to 2021 (by luck alone about 1 in 60), and in 6 of 12 after that. Relearning every weekend stays because Akhil asked for it; on these numbers it keeps the brain up to date, it doesn't make it earn more.

**Correction, 1 January, 11:10 PM IST.** The table above compares a brain renewed every month with one renewed every quarter. Both relearn, so "left alone" said too much. The quarterly one had also been picked as the best of seven on 2013 to 2021, the gap is small (0.032R a trade, give or take 0.017R), and in dollars the two are level in 2018 to 2024 (+$2,435 monthly, +$2,310 quarterly). Fair sentence: relearning every month was no better than every quarter; whether relearning beats never relearning was not tested. The test below does that.

## Fault: a second run in one weekend met its own twin (A668)
The job took its old brain from the branch's `latest` folder, where the first run of the same weekend had just put the new one. Today's last log shows it: agreement 1.0, 1,219 half hours against 1,219. So "agrees with the old brain" and "trades about as often" could not fail on Sunday. Now the old brain is the newest one made for an EARLIER Monday, read from the branch's dated folders; the log names it. This first weekend there is none, so the brain built into the bots is the old one. Proof, run 53174704160, 1 January, 11:31 PM IST: the same two brains now show agreement 0.823 (lot) and 0.923 (half hours) and 1,150 half hours against 1,219, and all marks are met. The timer on main checks out this branch, so no merge is needed.

## Never against weekly (A668). Written before the result, 1 January 2027, before 11:45 PM IST
Does a brain that learns again earn more than one that learned once and never again? Two brains, each judged apart: the half-hour brain, and the one that picks the lot of the formula.

- **Never:** learned once from everything that had ended before 1 January 2018. **Weekly:** learned again every Monday from everything that had ended. Every month and every quarter stand beside them for context and decide nothing.
- **Plain settings:** the same trees, inputs, three seeds (half-hour) and one (lot), no extra weight for newer trades, because that weight had been picked on these years. The bot's own brain does use that weight (half for every 3 years), so this tests learning again, not the exact brain on the demo. The demo's own trades are left out.
- **Picks and sizes** as in the bots: the half-hour limit and the three sizes move once a year from the answers of the two years before. Answers of 2016 and 2017 come from the same quarterly brain for all lines.
- **The decision, years 2018 to 2024:** the results in risks are summed by week, weekly minus never, and the weeks drawn again 10,000 times. At least 95% above zero: learning again earns more. At most 5%: it costs. Between: not shown either way. 2025 to 2026 is looked at once and decides nothing.
- Dollars, winners, losers and worst drop are shown for every line. Two tries counted (one a brain).
- Whatever comes out, the weekend relearn stays on, because Akhil ordered it. The result only decides what may be said about it.

### Result, the brain that picks the lot (run 53174704212), simulated, $10,000, the formula alone
Orders / losers / dollars / worst drop.

| Learns | 2018 to 2024 | 2022 to 2024 | 2025 to 2026 |
|---|---|---|---|
| no brain, every lot the same | 1,630 / 593 / +$1,395 / $831 | 705 / 248 / +$365 / $831 | 346 / 95 / +$3,627 / $1,073 |
| never | 1,618 / 590 / +$2,118 / $972 | 702 / 247 / +$203 / $972 | 346 / 95 / +$3,594 / $1,073 |
| weekly | 1,628 / 593 / +$2,396 / $652 | 705 / 248 / +$356 / $652 | 346 / 95 / +$3,688 / $1,073 |
| monthly | 1,626 / 593 / +$2,412 / $702 | 704 / 248 / +$460 / $702 | 346 / 95 / +$3,745 / $1,073 |
| quarterly | 1,621 / 591 / +$2,162 / $775 | 702 / 248 / +$349 / $775 | 346 / 95 / +$3,695 / $1,073 |

- **Weekly against never, 2018 to 2024: not shown either way.** In risks -3.7, above zero in 35.5% of the redrawn weeks. In dollars weekly has $278 more, which is inside chance.
- 2025 to 2026, looked at once, decides nothing: weekly +12.5 risks more, above zero in 99.2%. One possible reason: gold traded far above every price the never-brain had seen.
- The lot brain itself does something: even the one that never learns again made more than the same lot for every trade, +23.4 risks in 2018 to 2024, above zero in 98.2%.

### Result, the half-hour brain (run 53174704212), simulated, $10,000, half hours alone, never resting
Orders / losers / dollars / worst drop.

| Learns | 2018 to 2024 | 2022 to 2024 | 2025 to 2026 |
|---|---|---|---|
| never | 10,769 / 3,580 / +$11,997 / $4,319 | 4,365 / 1,512 / -$1,728 / $4,319 | 3,037 / 928 / +$12,097 / $1,902 |
| weekly | 10,118 / 3,535 / +$1,853 / $6,200 | 3,929 / 1,455 / -$4,981 / $6,200 | 4,326 / 1,413 / +$16,404 / $3,137 |
| monthly | 10,075 / 3,531 / +$4,930 / $4,589 | 3,769 / 1,337 / -$1,335 / $4,589 | 4,396 / 1,418 / +$17,468 / $2,565 |
| quarterly | 10,214 / 3,542 / +$2,126 / $6,138 | 3,892 / 1,408 / -$3,485 / $6,138 | 4,307 / 1,409 / +$12,870 / $1,813 |

- **Weekly against never, 2018 to 2024: not shown either way, and it leans against relearning.** 702.6 risks less (half hours are counted here without the account's limits, so the sum is large), above zero in 9.9% of the redrawn weeks; 5% or less would have meant that it costs.
- **2025 to 2026, looked at once, decides nothing:** the other way round, 690.1 risks more, above zero in 88.2%.
- The two periods disagree, so neither "relearning helps" nor "relearning hurts" may be said. The never-brain may not be put on the demo because of this table: that would be picking after seeing the result, its worst drop of $4,319 is over the $2,000 mark, and it loses in 2022 to 2024 too.
- **What may be said to Akhil:** the weekend relearn is on because he ordered it; in simulated tests from 2018 to 2024 it didn't earn more than a brain that never learns again, and in 2025 to 2026 it did. For both brains the difference from 2018 to 2024 is inside chance.
