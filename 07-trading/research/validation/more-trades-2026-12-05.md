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
