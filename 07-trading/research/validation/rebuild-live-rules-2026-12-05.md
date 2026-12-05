# A386: which strategies does the data support, in the simulator that matches the live account? (5 Dec 2026)

Akhil (5 Dec 2026): "I want the real strategy to be enhanced, make it possible."
Reading taken: A376 chose the bot's strategies with a simulator that A384 has shown over-counted trades (it let
cancelled orders fill). Redo that choice with the simulator that reproduced the 9 live trades, and keep only what
passes. That is the enhancement the evidence can support; nothing is promised beyond what the table shows.

## 0. Runs and pass rule (written and committed before any result)
Simulator: `research/live_gates.py` (A384): 1-minute bars 2009-03 to 2026-12-04, gates from the EA source,
ISM/ADP news by rule, rejected limits, 2R target. Base cost = the demo's: $0.20 spread, no commission.
Stress cost = $0.40 spread plus $0.20 a trade.
Streams: fresh_v and qm, long and short, on 1h, 2h, 4h, 6h, 8h, 12h, 1D = 28.
Order handling: 1h–8h as the live EA (any gate cancels a resting order). 12h and 1D as the rebuilt EA of A376
(a resting order survives rollover, news and spike gates and is cancelled only for the weekend); for these two
timeframes the live-EA handling is run as well and reported (4 streams × 2 = 8 extra runs on the long side and
short side of fresh_v and qm). Trials: 28 + 8 = 36 (count 256 + 36 = 292).
PASS: at least 300 trades; average R at least +0.05 in both halves (to 2017 / from 2018); average R above zero
at the stress cost. Reported beside it, not part of the rule: 2013–June 2019 (the weak stretch A381 found) and
10 Jan–4 Dec 2026 (data no test saw before A383).
With 36 trials one lucky pass is possible, so a pass is called "supported", not "proven"; the clean test stays
the live demo. If the passing set differs from the rebuilt EA (fresh_v long 12h only), the difference is reported
and any EA change waits for Akhil's yes. Demo only. Research only, not investment advice.
