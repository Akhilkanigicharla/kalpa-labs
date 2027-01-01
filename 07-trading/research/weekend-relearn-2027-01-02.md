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
