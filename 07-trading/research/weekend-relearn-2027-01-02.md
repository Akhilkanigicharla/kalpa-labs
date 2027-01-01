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
