# Gold bot: the test against the real demo record

Checked on 31 Dec 2026, from the broker's own deal lines and from the test's own code and price files.
Every figure below says whether it is the **real demo** or **simulated**. Losers are shown.

## The answer in six lines

1. **Real demo, 30 Nov to 31 Dec:** 44 trades closed, 12 won (27%), 32 lost, down $250.36. Average win $20.06, average loss $15.35.
2. **Antigravity's 20% is a fair reading.** Leave out four tiny quick wins (EMT, $1 to $15) and it is 8 of 40, exactly 20%. The old bot won 21%, v1.9 won 18% and v2.1 won 17%.
3. **The 40% and the 62% were never real win rates.** Both are simulated, and both count a trade closed a few cents past entry as a win. In the 62%, only 20 points are real wins. The other 42 points are trades closed about $0.90 ahead.
4. **The test does not disagree with the demo on these weeks.** Run over the same five weeks with each day's version, the test takes 57 trades, wins 16 (28%) and loses $728 (simulated). The demo won 27% and lost $250.
5. **The profit totals given on 24 Dec were too high.** v2.2 was given as +$11,411. Re-run with the corrected fills it is +$5,809, and +$1,982 at double costs. The profit rule (stop to entry at half the risk) was given as +$2,856. Re-run it is a loss of $800, and a loss of $4,627 at double costs.
6. **44 trades cannot prove or disprove a long run profit.** They do rule out 40% and 62% as true win rates.

## 1. The real demo record (real)

Source: the broker's deal lines in the demo terminal's journal and the bot's own log, read on 31 Dec. 40 of the 44 trades come straight from deal lines. The other 4 (22 to 24 Dec) come from the bot's log lines and the earlier trade list. The total matches the account balance to within $0.19.

| Version that opened the trade | Trades | Won | Win rate | Result | Average win | Average loss |
|---|---|---|---|---|---|---|
| Old bot (27 Nov build) | 19 | 4 | 21% | -$177.44 | $42.39 | -$23.13 |
| v1.4 | 2 | 2 | 100% | +$17.29 | $8.64 | none |
| v1.5 | 3 | 1 | 33% | -$29.90 | $3.08 | -$16.49 |
| v1.7 | 2 | 1 | 50% | +$20.75 | $37.84 | -$17.09 |
| v1.9 | 11 | 2 | 18% | -$54.32 | $5.28 | -$7.21 |
| v2.1 | 6 | 1 | 17% | -$27.79 | $1.38 | -$5.83 |
| v2.7 | 1 | 1 | 100% | +$1.05 | $1.05 | none |
| **All** | **44** | **12** | **27%** | **-$250.36** | **$20.06** | **-$15.35** |

v1.6, v1.8, v2.0 and v2.2 to v2.6b opened no trade. No version has more than 11 trades of its own.
The new bot alone (from 10 Dec): 25 trades, 8 won (32%), down $72.92. Average win $8.90, average loss $8.48.
One buy opened on 31 Dec under v2.9 was still open when this was read (10:06 UTC) and is not counted.

| Setup | Trades | Won | Result |
|---|---|---|---|
| Old bot's level trades | 19 | 4 | -$177.44 |
| Pullback M5 | 9 | 1 | -$38.85 |
| Volume profile H1 | 5 | 1 | -$51.75 |
| EMT M5 | 4 | 4 | +$21.42 |
| Pullback M15 | 3 | 1 | -$16.35 |
| Williams breakout | 2 | 1 | +$32.64 |
| Donchian H1 | 1 | 0 | -$2.96 |
| Donchian H4 | 1 | 0 | -$17.07 |

| How the trade ended | Trades | Result |
|---|---|---|
| Stop loss | 23 | -$402.31 |
| Target | 7 | +$187.90 |
| Closed before news | 7 | -$24.30 |
| Bot's own exit rule | 6 | -$13.03 |
| Profit lock | 1 | +$1.38 |

The earlier count of 41 trades, 10 won, down $247.59 was right up to 24 Dec 06:00 UTC. Three trades closed after it: Williams -$5.20, Volume profile +$1.38, EMT +$1.05.
The earlier trade list had the wrong stop, target and close reason on 5 old bot trades, and two open times swapped. The money was right. The corrected list is `real-demo-trades-44.csv`.

## 2. Why 27% real against 62% simulated

The 62% is the simulated win rate of the profit rule that v2.2b and later run: once a trade is ahead by half its risk, the stop moves to entry plus costs. 41 of the 44 demo trades ran before that rule was installed (24 Dec). So the two numbers were never about the same thing.

What the simulated win rates are made of (same list of 10,871 trades, 2018 to 2026, corrected fills):

| Exit rule | "Wins" | Real wins (a quarter of the risk or more) | Tiny wins | Average tiny win | Result | At double costs |
|---|---|---|---|---|---|---|
| The list's own exits | 23.3% | 20.0% | 3.3% | $2.14 | +$8,535 | +$4,708 |
| v2.2 lock (told as 40%) | 43.6% | 35.8% | 7.7% | $1.15 | +$5,809 | +$1,982 |
| Profit rule (told as 62%) | 63.0% | 20.5% | 42.5% | $0.90 | -$800 | -$4,627 |

The profit rule turns many small losers into $0.90 wins. It also cuts the big winners: the average real win falls from $36 to $16. Higher win rate, lower result.

The last two rows include the later rule that the bot itself never closes a trade at a loss, as the demo runs now. The figures given on 24 Dec did not have that rule, so these are the nearest corrected figures, not the same run repeated.

The same thing on the real demo trades: walk each of the 41 real trades that have prices through the profit rule from its real entry. It gives 22 "wins" of 41 (54%) and still loses $195, against the real 11 wins and -$279 (simulated exits on real entries).

So the plain truth on win rate: without tiny wins, the test's own rate has always been about 1 trade in 4, and the demo is at about 1 in 4.

## 3. The same weeks in the test, trade by trade

**Prices used.** The test's public OANDA 1 minute gold prices end on 11 Dec 2026, 18:07 UTC. No backtest had covered a demo day after that. For 11 to 31 Dec this audit used Yahoo gold futures 5 minute bars, moved onto the broker's prices by the gap seen at the real fills each day (it misses those fills by $0.37 in the middle case, and by $1.47 when a day is predicted from the other days only). Three trades have no futures bar at their minute and are not replayed.

**Check A, exits: each real trade through the test's fill rules** (file `fill-each-real-trade-through-the-test.csv`).
From the real entry, stop and target, does the test end the trade the same way for the same money?

| | Trades | Won | Result |
|---|---|---|---|
| Real demo | 41 | 11 | -$279.12 |
| Test's fill rules on the same entries (simulated) | 41 | 11 | -$310.27 |

32 of 41 end the same way within $1 or 10%. The test is a little harder on the trades than the broker was. Costs, spread, slippage and the server clock are not where a gap comes from.

**Check B, entries: the test's own entry rules over the same weeks** (files `match-real-trades-against-the-test.csv`, `why-the-test-skipped-a-real-trade.csv`, `trades-only-the-test-took.csv`).

| | Trades | Won | Result |
|---|---|---|---|
| In both | 20 | real 7, test 6 | real -$55.33, test -$231.27 |
| Only the demo took | 24 | 5 | -$195.03 (real) |
| Only the test took | 37 | 10 | -$499.88 (simulated) |
| **Test, all (simulated)** | **57** | **16 (28%)** | **-$728.27** |
| **Demo, all (real)** | **44** | **12 (27%)** | **-$250.36** |

| Version | Demo, real | Test on the same days, simulated |
|---|---|---|
| Old bot | 19 trades, 4 won, -$177.44 | 29 trades, 6 won, -$374.74 |
| v1.4 | 2, 2 won, +$17.29 | 1, 1 won, +$2.70 |
| v1.5 | 3, 1 won, -$29.90 | 5, 3 won, -$31.58 |
| v1.7 | 2, 1 won, +$20.75 | 5, 3 won, -$41.40 |
| v1.9 | 11, 2 won, -$54.32 | 9, 0 won, -$207.94 |
| v2.0 | none | 3, 0 won, -$74.19 |
| v2.1 | 6, 1 won, -$27.79 | 3, 1 won, -$9.19 |
| v2.7 | 1, 1 won, +$1.05 | 2, 2 won, +$8.07 |

The test uses each day's version for which setups are on, how many may be open and the lot rule. Its exits are the plain ones (stop, target, the setup's own exit). The demo lost less than the test because the bot's own closes cut losers short: the six trades it closed before news lost $19.10, and left alone they would have lost $156.60 (simulated).

Why the test did not take 15 of the new bot's 25 trades:

- **9 trades:** the test has the same signal at the same minute with nearly the same stop (for example $6.80 against the real $6.75). It skipped them because its two places for that setup were already held by its own earlier trades.
- **4 trades:** the test has no such signal (one EMT, two Volume profile, one Pullback M15).
- **2 trades:** no futures price bar at that minute.

Of the old bot's 19 trades the test takes 10. The 9 it misses are all from 7 to 9 Dec. This audit did not find out why.

## 4. Causes checked, one by one

| Possible cause | Finding | Evidence |
|---|---|---|
| How a win is counted | **Main cause of 62% and 40%.** | Section 2. |
| An error in the old exit replay | **Main cause of the too high profit totals of 24 Dec.** When the shifted price touched the old stop, the old replay credited the list's own result for that trade. It also had no slippage. Already replaced in the current code. | v2.2: +$11,411 told, +$5,809 re-run. Profit rule: +$2,856 told, -$800 re-run. |
| Where the test's profit comes from | **The reason a 25% win rate looked fine on paper.** The list earns its money on a few long trades. | 2018 to 2026: all trades +$11,991, the best 1% (108 trades) +$20,282, the other 99% -$8,291. Trades held a day or more +$43,830, all shorter ones -$31,839. On the demo no trade got past 2 times its risk. |
| Costs, spread, slippage | Not a cause. | Check A: -$310 simulated against -$279 real. |
| Server clock | Not a cause. | 17 of the 20 matched trades open in the same minute. |
| Look ahead in the entries | None found for the setups compared. | The bot produced the same signals live, to the minute, with the same stop size. |
| Fills inside a bar | Small. | On 50 of 13,348 list trades the 1 minute prices touch the stop and the list does not stop them: about $1,550 over 11 years. |
| News and Friday closures (live, not in the list) | Small in the test, and they helped on the demo. | Put onto the list they take 16% off its simulated profit ($14,504 to $12,161). |
| Position sizes | Not a cause. | Demo and test both trade 0.01 lot except EMT. |
| Overnight swap | Not checked here. | The newer simulated tables count it. This audit did not repeat that. |
| Trades hidden at the end of the price file | A blind spot, not a wrong total. | The lists leave out every trade of a trend still running when the price file ends. On today's file that is 35 pullback entries of the trend now running, among them the pullback trades the demo took. This is by design in the code, and a separate replay exists for recent weeks, but it was not run after 11 Dec. This audit kept those trades. |

## 5. What is still wrong in the current test, and can it be trusted

- **Exits: trust them.** The current fill model reproduces the real exits and is slightly harder than the broker.
- **It pays a target too little.** A trade that reaches its target is closed at that minute's opening price. Over 11 years this takes about $1,100 off the list. It errs on the safe side.
- **It cannot see recent weeks.** The price file stopped on 11 Dec and the lists drop the running trend's trades. Every "recent weeks" figure needs the extended replay built for this audit.
- **Places can be held by trades the account never took.** That is why the test skipped 9 real pullback trades.
- **The corrected totals with broker lot steps and swap** (v2.2 -$743, profit rule -$4,857, both at double costs, 2018 to 2026) were not re-run here. My own re-run without those two things gives +$1,982 and -$4,627, so they point the same way.

What the corrected test says today (simulated): the profit rule loses, the v2.2 lock is near zero at double costs, and the plain list is positive only because of its best 1% of trades. None of it has a forward demo profit behind it.

## 6. What 44 trades can and cannot show

| If the true win rate were | Chance of 12 wins or fewer in 44 | Chance of 10 or fewer in 41 |
|---|---|---|
| 62% | about zero | about zero |
| 40% | 5.6% | 2.7% |
| 25% (the test's own rate) | 71% | 55% |
| 20% | 91% | 82% |

- The true rate behind 12 of 44 lies between 16% and 42% (95% range). A true 20% would give 12 wins or more about 15% of the time.
- **Can show:** 62% and 40% are not the bot's real win rate. A rate near 25% fits.
- **Cannot show:** whether the long run profit is real. That profit rests on about 1 trade in 100, and 44 trades contain none of those. Drawing 21 trades from the list at the demo's mix, the test itself ends below -$94 (the demo's result on those trades) between 7% and 25% of the time, and above zero only 47% to 66% of the time.
- No single version has enough trades (11 at most) to be judged alone.

## 7. Every figure given before, and what to use instead

See `figures-given-before-and-corrected.csv` for the same list as a table.

| Given on | What was said | What it was | Use instead |
|---|---|---|---|
| 17 Dec | v1.5: 36% wins, +$9,183 | Simulated, old exit replay | Cannot be corrected, do not use. |
| 19 Dec | $14,504 (was $13,484), "about 1 in 4 wins is normal" | Simulated, 2016 to 2026, plain exits | Win rate right (24%). Money: +$9,944, and +$4,891 at double costs. |
| 22 and 23 Dec | v1.8 $9,111, v1.9 $9,498, v2.0 $10,775, wins 24% to 25% | Simulated | Win rates right. Money about 30% too high, not re-run version by version: do not use. |
| 24 Dec | v2.1 $10,832, $6,603 at double costs | Simulated, old exit replay | About +$8,500, and about +$4,700 at double costs (2018 to 2026, the same list with plain exits; v2.1's own guards not re-run). |
| 24 Dec | v2.2 +$11,411, +$6,358 at double costs, "40% of trades win" | Simulated, old exit replay | +$5,809, and +$1,982 at double costs. 44% "wins", of which 36 points are real wins. |
| 24 Dec | v2.2 +$9,874, +$6,047, 39.4% | Same | Same as the line above. |
| 24 Dec | Profit rule: 62% win, +$2,856, -$2,197 at double costs | Simulated, old exit replay | -$800, and -$4,627 at double costs. 63% "wins", of which 20 points are real wins. |
| 24 and 25 Dec | Exit brain $5,828, $5,303, with sizer $6,524, and $2,045 | Simulated, old exit replay | Cannot be corrected here, do not use. The later corrected run says the brain loses. |
| 25 Dec | "The replay won 25% against 21% here" | 25% simulated, 21% the old bot's real rate | Both rates are right. No replay covered a demo day after 11 Dec at that time. |
| 25 Dec | Final brain table: v2.6b -$2,544, v2.7 -$4,146 at double costs | Simulated, corrected fills | Not re-checked here. Same direction as this audit. |
| 31 Dec | v2.9 table: v2.7 -$4,146, v2.9 -$14,350 | Simulated, corrected fills | Not re-checked here. Same direction as this audit. |
| 24 Dec | Demo: 41 trades, 10 won, -$247.59 | Real | Right at that time. Now 44, 12 won, -$250.36. |
| 31 Dec | "27% against 62%" | 27% real, 62% simulated | Section 2. |

## 8. What this audit could not do

- Replay with the bot's tree gate, brain gate, daily trade limit, day stop and its 17 restarts. They are not in the test.
- Use the research news calendar. The run used payroll dates by rule, so the test's news gate may differ on a few days.
- Check swap, and re-run the tables that use broker lot steps.
- Explain the 9 old bot trades of 7 to 9 Dec that the test does not take.
- Use 1 minute futures bars for 11 to 31 Dec. Yahoo returned only 5 minute bars for those days.

## 9. Code

- `research/demo_audit.py`: checks A and B. `research/demo_audit_data.py`: the real trades, the price join, the fill walk.
- `research/demo_audit_why.py`: the step where the test drops a real trade. `research/demo_audit_guards.py`: news and Friday closures on the list.
- `research/demo_audit_more.py`: what the win rates are made of, and the list re-walked with the current fills.
- `research/validation/demo-real-trades-2026-12-31.csv`: the 44 real trades. `tests/test_demo_audit.py`: 13 tests.
- `.github/workflows/gold-demo-audit.yml`: runs it all, read only. Result lines start with a tag (FILL, MATCH, WHY, TEST, GUARD, WINS, WALK).

Research only. Nothing on the demo was changed and no trade was placed. Not investment advice.
