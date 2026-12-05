# A385: can the live bot take more trades without getting worse? (5 Dec 2026)

Akhil (5 Dec 2026): "Update the strategy, take more trades and give me results."
Reading taken: find settings that make the bot on the demo trade more often, using only inputs the live EA
already has (so no new code is needed on the server), and measure them in the simulator that reproduced his 9
live trades (A384). "More trades" is only worth having if each trade is not worse than now.

## 0. Variants and pass rule (written and committed before any result)
Simulator: `research/live_gates.py` as in A384 (1-minute bars, gates from the EA source, ISM/ADP news by rule,
$0.20 spread, no commission as on the demo, 2R target), 2009-03 to 2026-12-04.
- B  now: the 7 limit-order strategies that are switched on, news block ±120 min, spike filter 3 × ATR.
- M1 more strategies: B plus the 3 limit-order strategies the EA has but keeps off (fresh_v short 4h, qm long 2h,
  qm short 4h; inputs inp_W_FreshShortH4, inp_W_QmLongH2, inp_W_QmShortH4).
- M2 shorter news block: B with ±30 minutes (inp_NewsBlockMin).
- M3 no spike filter: B with the M15 spike check off (inp_MixSpikeAtr set very high).
- M4 all three together.
4 new trials (count 252 + 4 = 256). The EA's two EMA9 strategies use market orders and are not in this simulator.
Reported for each: trades a week, win rate, average R, total R, both halves (to 2017 / from 2018), 2026 alone,
and the number of trades in the week 30 Nov–4 Dec 2026.
PASS (worth putting on the demo as the default): more trades than B, and average R above zero in both halves,
and average R not below B's in either half.
If a variant only gives more trades at the same or worse result per trade, it is reported as that, and whether
to switch the demo to it is Akhil's choice. Nothing here is for real money. Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `f59ecc0`)

**Short answer: 0 of 4 pass. The settings do add trades (up to 17% more), and every added trade has the same slightly negative result as the ones the bot already takes. No setting was changed. Trials count is now 256.**

| Variant | Trades 2009–2026 | A week | Win % | Avg R | Total R | To 2017 | From 2018 | 2026 trades | 2026 total R | Week 30 Nov–4 Dec | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B now | 17,791 | 19.2 | 34.6% | -0.019 | -342.7 | -0.029 | -0.009 | 839 | -51.1 | 14 | now |
| M1 more strategies | 20,159 | 21.8 | 34.7% | -0.020 | -397.3 | -0.023 | -0.016 | 968 | -34.1 | 16 | fail |
| M2 news block 30 min | 18,486 | 20.0 | 34.6% | -0.018 | -337.6 | -0.026 | -0.011 | 880 | -62.1 | 19 | fail |
| M3 no spike filter | 17,624 | 19.1 | 34.5% | -0.021 | -369.1 | -0.027 | -0.014 | 826 | -49.4 | 14 | fail |
| M4 all three | 20,865 | 22.6 | 34.7% | -0.021 | -444.5 | -0.017 | -0.025 | 992 | -48.9 | 22 | fail |

The three strategies M1 adds, over 2009–2026: fresh_v short 4h 1,983 trades at -0.001R; qm long 2h 275 trades at -0.140R; qm short 4h 110 trades at -0.127R.

Notes:
- These counts have no sizing skip (results are in R, not tied to a $10K account), so the week shows 14 for B where A384's account-sized run showed 12 and the live account 9.
- The spike filter does not cost trades: without it the bot takes slightly fewer (a filled order keeps its strategy busy).
- A384's reply to Akhil gave 878 trades for the old mix in 2026; the right sum is 839. The −51R was right.

### What the numbers say
1. **More trades is easy and changes nothing:** 19 a week now, 23 with everything switched on, all at about −0.02R a trade before any commission.
2. **Trade count is not what holds the bot back.** Each trade is a coin flip at a 2R target that wins 34.6% of the time; a break-even coin at 2R wins 33.3% and the spread and gaps take the rest.
3. **Nothing here justifies changing the demo settings**, and nothing is for real money.

Run again: `cd 07-trading && python3 research/more_trades.py /tmp/gold_m1_stitched.parquet` (about 4 minutes). Numbers: `reports/more-trades-2026-12-05.json`. Research only, not investment advice.


## Correction, 5 Dec 2026 (A388)
The MetaQuotes-Demo export used for 2026 is stamped server time minus 2 hours, not UTC, so March–October 2026 bars were one hour off in this run. Re-run on the corrected clock: no verdict changed; 2026 figures moved (12-hour buys at 2R −7.4R instead of −4.2R; rebuilt-EA order handling −15.9R instead of −10.8R; old live mix −57.6R instead of −51.2R); the 9-of-9 live match (winter week) is unchanged. Details: `broker-data-backtest-2026-12-05.md` section 1a.
