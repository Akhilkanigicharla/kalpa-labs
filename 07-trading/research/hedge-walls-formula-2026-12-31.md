# Hedge, the 90% walls and a new gold formula (A641)

Akhil, 31 Dec 2026: "buy and sell hedge if our gold ml brain has that capability to figure it out ... if those or not sufficient drivate a
new formula which satisfy our needs ... one strategy which has 90% success rate claim check those two", and "if you a deriving a gold formula
for 90% success rate give it real shot ... don't fake numbers".

Written and committed before any result. Everything here is SIMULATED on OANDA one-minute gold prices, 2010 to 11 December 2026. Research only:
no server, no orders. Code: `research/hedge90.py`.

## 1. The maths of a buy and sell hedge

- Buy q and sell q at the same moment. If the price moves by x, one leg makes q x and the other loses q x. Together: 0, minus two spreads and two
  nightly fees. No forecast, no profit.
- Closing the winner "banks" q x, and the other leg now stands at minus q x. The account's total value has not moved by a cent. What has changed is
  the position: it is now the losing side alone, opened at today's price.
- So every hedge equals a plain trade opened at the moment one leg is closed, plus one extra spread. All of its profit must come from WHEN and WHICH
  leg is closed. That is a forecast, and it can be tested.
- The reel (BotByBishop): 0.02 buy and 0.02 sell at 3630, the winner closes at +$3, and 8 dollars from the start 0.08 more goes on the losing side.
  Open position 0.10, five times the first leg, against the move. Goal +$14 on the open legs, about $20 a round. No stop. It wins whenever the price
  comes back about 3 dollars, and loses everything the first time it doesn't. That is why its win rate looks near 100%.

## 2. The maths of a 90% win rate

- A trade with goal t and stop s on a price without direction wins with chance s / (s + t). Any win rate can be drawn that way: goal 1, stop 9 gives
  90% wins and exactly nothing earned, minus costs.
- Our own rule: a win counts from a quarter of the risk. Goal 0.25, stop 1: chance alone wins 80%, and 80% is also the point where it earns nothing.
  A true 90% there would earn 0.9 x 0.25 - 0.1 x 1 = +0.125 of the risk a trade. So a brain must lift 80% to 90%. That lift is the whole question.
- ATrain's walls as drawn (stop behind a thin wall, goal in the middle of the range or the opposite wall): goal about 5 to 10 times the stop. Chance
  alone wins 9% to 17%. A 90% win rate with that drawing would need a forecast nobody has shown. The reel names no trade count, period or costs.

## 3. Sources read before building

- Forecast-to-Fill (arXiv 2511.08571, gold futures 2015 to 2025): daily trend score plus 50-day momentum, stop 2 ATR, trail 1.5 ATR, 30 days at most.
  Taken: the whole rule as one row, with our costs. Not given in the paper: the smoothing length (we use 0.94) and the results by trade.
- Revisiting time-series foundation models in finance (arXiv 2511.18578): boosted trees beat ready-made forecasting models on daily returns. Taken: trees are the brain,
  Chronos (Amazon, Apache-2.0) runs beside it only as a comparison. Chronos was trained on data that can include the test years, which flatters it.
- mql5.com 784406 (56,724 arbitrary gold trades): a nearer goal lifts the win rate and lowers the average result. Our table 1 repeats it on our data.
- mql5.com 782897 (a LightGBM gold model by year): profit factor 1.06 for 2017 to 2023 at doubled costs. A fair idea of what honest looks like.
- Lopez de Prado, Advances in Financial Machine Learning: purged training, calibrated second-stage model, correction for the number of tries.
- Data looked at and not used: SPDR gold trust holdings (the page forbids reproduction without written permission), news forecasts (no free legal
  history of what economists expected; the price's own reaction to the release stands in), GLD option chains (no free legal history back to 2010 found; CBOE's
  gold volatility index GVZ from FRED stands in).

## 4. The moments the brain may trade (known at that minute, both sides unless named)

1. A grid: 02:00, 06:00, 10:00, 14:00 and 18:00 broker time every trading day. 2. Every entry of the bot's setups, its own side. 3. The first touch of the day's
volatility wall. 4. Hedge moments: a pair opened at 03:00 broker time has moved a quarter of the daily ATR.

Inputs: the final brain's 103, plus (second version) outside data: two-year yield, ten-year yield, inflation expectation, curve, dollar index, gold
volatility against real volatility, funds' positions, the price's and the euro's own reaction since the last big release, day of the month, daily trend, ADX, 12-month move.
Each counts only from the moment it was public.

Two exits. **Goal**: closed at +0.25 of the risk after costs and three nights' fees (so a win still counts as a quarter if it takes some days). **Lock**: at +0.35 the stop jumps to +0.25 after costs, then follows
half a risk behind the best price (his rule: a trade in profit doesn't close at a loss, and the bot never closes a loser itself). Stop: half or one daily ATR.

## 5. Tries, all counted: 34

- New formula: 2 stops x 2 exits x trade only the best 10%, 3% or 1% of moments by calibrated chance x 2 input sets = 24.
- Hedge for his account: close the leg against the move (follow), the leg with the move (the reel's way), or the brain's choice; his trailing steps or
  the lock = 6. Hard stop of one daily ATR on the whole basket, no added lots.
- Walls with the brain choosing the side: 2 exits = 2. Forecast-to-Fill: 1. Best of the new formula under his exact steps: 1.
- Not tries, shown for his question: the reel exactly, the reel with a 2% basket stop, the walls as drawn, the win-rate table, Chronos.

## 6. Marks

Years: the brain needs 2010 to 2012 to learn, each year is scored by a brain that only saw earlier years (trades closed 10 days before it began).
Choose on 2013 to 2017. Check on 2018 to 2024. 2025 to 2026 opened once, only for a row that passes the check. (Earlier tests of ours have seen those years,
so it stays a weak proof.) Double costs, night fees, 0.01 lot steps, $10,000, 0.5% a trade, at most 2% open, 1% day stop.

- **Choosing** in the new formula: among settings with 100 trades or more and a profit, the highest win rate. If none earns, the best average result, and
  it is then reported as failed at this step.
- **Good formula**: 2018 to 2024 has 100 trades or more, a profit, profit factor 1.10 or more, 5 of 7 good years, worst drop under $1,500, beats 95 of 100
  copies with the same side, minute and stop on random days of the same year, and its weekly t is above the luck line for 34 tries.
- **90% found**: a good formula whose win rate (wins of a quarter of the risk or more, after all costs) is 90% or more in 2018 to 2024 AND 2025 to 2026.
- Leak checks: 200 moments with every later price replaced by rubbish must give the same inputs; a brain trained on shuffled answers must score like a coin
  (AUC 0.48 to 0.52); entries one minute later must not turn the result over.
- Whatever comes out goes in the ledger with its losers, passed or not. Nothing goes on the demo without his yes.

## 7. One candidate added at 5:35 PM, before any run of this file

The run of A640 (72 ways to let trades run, 52953717599) is in: letting every trade run a week with the 12-month trend made +$1,982 in 2018 to 2024 at double costs
where his steps lost $1,492 on the same trades, but random days did as well (42 of 100), so it failed. Its choosing years (2010 to 2017) show one thing that fits his own
rule: with his exact steps, only the H1 and H4 breakouts earn, and with the daily trend they had +$836, profit factor 1.32, worst drop $233. That one setting gets
one check on 2018 to 2024, same marks, with the luck line for 34 + 1 + 72 tries. Its later years had not been looked at in this form when this was written.

## 8. Results (run 52957603366, simulated, double costs, $10,000)

Leak checks: 200 moments, no input changed when later prices were replaced; a brain trained on shuffled answers scored 0.504.

| 2018 to 2024 | Trades | Wins (a quarter of the risk or more) | Tiny wins | Losers | Result | Worst drop | Good years | Verdict |
|---|---|---|---|---|---|---|---|---|
| New formula (stop half a daily ATR, goal, outside data, best 3%) | 668 | 537 (80.4%) | 1 | 130 | +$542 | $832 | 3 of 7 | failed: too few good years, t 0.77 |
| Hedge, 2% basket, close the losing leg, his steps | 716 | 150 | 200 | 366 | +$7,016 | $1,869 | 4 of 7 | failed: one trade held 756 days made $4,088 |
| The plain trade beside it | 716 | 150 | 280 | 286 | +$7,628 | $1,346 | 4 of 7 | the second leg only costs money, $612 here |
| Walls, the brain picks the side | 720 | 500 | 48 | 172 | -$1,381 | $1,500 | 0 of 7 | failed |
| Walls as drawn (goal: middle) | 721 | 113 | 0 | 608 | -111.7 R | 116.7 R | | wins 15.7%; chance alone 16.7% |
| Slow breakouts with the daily trend, his steps | 605 | 108 | 256 | 241 | +$196 | $610 | 3 of 7 | failed |

- **The reel exactly:** 97.4% of its rounds win about $17; $10,000 is empty on 4 December 2023, $1,000 on 21 September 2010. Started in any January from 2010 on, it is empty every time. With a $200 basket stop: 90% of the rounds win $18, the others lose $197, and the money is gone by March 2014.
- **How high the win rate can go:** goal a quarter of the risk, stop one daily ATR, 2013 to 2017: any moment 76.0%, the brain's best tenth 81.0%, and 80% is needed to earn nothing. 90% was not reached anywhere with a profit and enough trades.
- **What the brain adds:** it ranks moments slightly better than a coin (0.53 to 0.55). The chance it named (78.9%) matched what happened (80.3%). With a goal of three times the risk the same picks earned more a trade (+0.28 R against +0.02 R): a near goal gives the win rate and takes the money.
- Outside data helped a little in the choosing years and not after. Chronos on daily closes: 75.5% wins, +0.001 R a trade in 2018 to 2024, no better than any moment.
