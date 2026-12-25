# A593: the final gold brain for the demo (rules written before any result)

Akhil, 25 Dec 2026: "right trailing sl and trade need to close in profit", "go through all things I asked ... add everything in
this final brain", "use orderflow and fvp order block and everything a quant can think of", "Install all". Demo account only.
Research and simulation, not investment advice.

## What it is
- Every trade keeps his rule: at +0.5R the stop goes to entry plus costs, then it only moves up. The bot never closes a loser.
- The brain never skips a trade. It chooses the lot size and one of two step sizes for the trailing stop:
  his steps (0.5R at 1.5R, 1.5R at 2.5R, 60% from 4R) or wider ones (0.5R at 1.5R, 1.5R at 3R, 50% from 5R).
- 103 inputs, worked out by the EA's own file from closed bars. The training compiles that same file, so there is one formula.
- Order flow is a stand-in: minute volume times where the minute closed in its range. Spot gold has no public trade tape.
- Models: LightGBM, 250 trees, one seed, settings fixed here and not tuned. One model per step size, learning net R at double
  costs. A third model that learns from winners only is logged beside them and never acted on.
- Lot size from where a trade's score sits among the previous two years' out-of-sample scores: lowest third 0.5x, middle 1x,
  top third 1.5x. Second version, because he asked for 2x and 3x: best 5% 2x, best 1% 3x, inside the 2% open-risk cap, the 0.10
  lot cap and the 1% day stop.
- Three setups that lost in earlier tests (VWAP fail M5, EMT M5, Friend SMC M15) come back at weight 0.125 because he asked.

## Test (trials T0169 to T0172)
Walk-forward by year 2015-2026 (each year learns only from trades closed 10 days before it began), account replay 2017-2026 on a
fixed $10,000 with the demo's own rules. T0169 lots 0.5-1.5x; T0170 up to 3x; T0171 T0169 plus the three setups; T0172 T0170 plus
the three setups. Beside them: the demo's v2.6b, and his rule alone. Shown for each: profit, worst drop, losers, bad years.

**This is not proof.** 2017-2026 has been looked at by more than 170 earlier trials. It can show that a version is bad, not that
it is good. The demo's own trades from 28 December are the first clean evidence.

**What goes on the demo:** he has ordered the brain on. The version with the higher profit divided by worst drop over 2017-2024
at double costs is offered for Monday. If every version is worse than the demo's v2.6b on both profit and worst drop, he is told
that before it is installed. Real money is not part of this.

## Result (workflow run 51787036297, 25 Dec 2026, simulated on a fixed $10,000)
| Version | 2017-24, double costs | worst drop | losing trades | losing years of 8 | 2025-26, double costs | 2017-24, normal costs | 2025-26, normal costs |
|---|---|---|---|---|---|---|---|
| Demo v2.6b (his rule + lot sizer) | -2,544 | 3,282 | 2,672 of 6,845 | 5 | -128 | -286 | -28 |
| His rule alone, normal lots | -4,331 | 4,578 | 3,065 of 7,866 | 7 | +147 | -1,652 | +343 |
| T0169 final brain, 0.5x-1.5x | -3,676 | 4,225 | 3,092 of 7,955 | 6 | +909 | -648 | +1,154 |
| T0170 final brain, up to 3x | -3,354 | 4,298 | 3,086 of 7,942 | 6 | +1,093 | -201 | +1,344 |
| T0171 T0169 + 3 setups | -4,503 | 4,711 | 3,611 of 9,531 | 6 | +53 | -1,166 | +477 |
| T0172 T0170 + 3 setups | -4,195 | 4,729 | 3,606 of 9,515 | 6 | +237 | -734 | +667 |
| **T0173 v2.7 as installed: T0172 with his steps on every trade** | -4,146 | 4,489 | 3,605 of 9,515 | 6 | -337 | -685 | +93 |

- Over 2017-2024 at double costs every version loses more, with a deeper drop, than v2.6b. That is a fail by the rule above. It goes
  on the demo because Akhil ordered it, and he is told this first.
- The scores carry some information: rank correlation 0.044 (2017-24) and 0.098 (2025-26); T0169 beats 98 of 100 copies of itself
  with shuffled scores. The edge is smaller than the trading costs.
- VWAP fail M5 and EMT M5 average -0.23R a trade after double costs, Friend SMC M15 +0.02R.
- Look-ahead test: 80 trades, no input changed when later prices were replaced by rubbish. EA reader against LightGBM: gap 0.
- The preset follows "Install all": up to 3x and the three setups. T0170 did better than T0172 in both periods.
- A594 (25 Dec): the wider steps are off on the demo, so every trade trails exactly by his steps. T0173 is that build (run 51789926176).
  It loses more than v2.6b in both periods at double costs.

## Carry on from here (written 25 Dec 2026, before the weekly Claude limit)

Demo only. Trading code is outside the free builder's limits (`00-hq/autoship/README.md`), so each build step below waits for a
Claude session; the free teams may write rules down, never bot code. Order of work, one group at a time, each with its own tag,
the smallest size and the last working preset as rollback:

1. **After the v2.7 install** (workflow `gold-bot-deploy.yml`, run 51790439751): the bot's log must show "final brain on: 103 inputs",
   the preset must be `Demo_v27_final_10K.set`, and `kalpa_market.csv` must be fresh. If not, deploy `Demo_v26b_rule_10K.set`.
2. **Quick $2 to $3 trades and the grid.** Grid: at most 3 legs that share one trade's risk. No martingale, nothing added to a trade
   beyond that shared risk. The 2% open-risk cap and the daily loss stop hold for everything together.
3. **KalpaGRStyle** (`07-trading/ea/kalpa_gr_style/`) and 5 trades a day at the smallest size; check the total trade count and the
   open risk with everything on.
4. **Reel setups**: harmonic, chart pattern, Fibonacci, CRT and sniper entries, from written rules that use closed bars only.
5. **Critical Trading's 13 rules**: tested on gold (T0116, none passed the gates); they go in as small tagged trades because Akhil
   asked for all of them. Say so when showing results.
6. **Big AI models' forecast** as one more input, run on GitHub's machines (`gold-forecast-feed.yml`, PR 358 starts it hourly).
7. **Weekly retrain** on the demo's own closed trades.

For every group: Akhil's trailing rule on every trade (+0.5R to breakeven plus costs, then steps), a stop is the only thing that
closes a loser, the tests in `tests/test_final_brain.py` pass, and the result is shown with its losers and marked simulated or demo.
Years already looked at are never used as proof.
