# A387: a bot that wins more than 50% of its trades on every timeframe, lower ones included (5 Dec 2026)

Akhil (5 Dec 2026): "I want the latest bot that beats 50% in real time, which includes all the trades in all the
time frames including lower."
Reading taken: 50% = win rate. Measure, with the simulator that reproduced his live trades (A384), what the
bot's entry does on every timeframe when the target is set so that more than half the trades win, and what
that earns. A380 did this with the older simulator, which over-counted trades; this is the corrected version.

## 0. Runs and pass rule (written and committed before any result)
Simulator `research/live_gates.py`: 1-minute bars 2009-03 to 2026-12-04, live gate rules, ISM/ADP news by rule,
rejected limits, the demo's cost ($0.20 spread, no commission). A win = a trade that ends above zero.
Streams: fresh_v long and short on 5min, 15min, 30min, 1h, 2h, 4h, 12h (wait 20 / hold 48 bars on 5–30min as
before) = 14, each at targets 2R, 1R, 0.75R, 0.5R = 56 runs. 26 of them are new settings
(count 292 + 26 = 318 would undercount: all 56 are new in this simulator, so count 292 + 56 = 348).
Reported per run: trades, win rate, average R, both halves (to 2017 / from 2018), 2026.
Reported per target for "all timeframes together" (the bot Akhil describes): trades a week, win rate, total R.
PASS for a run or for a combined bot: win rate above 50%, and average R above zero in both halves, and average R
above zero at the stress cost ($0.40 spread + $0.20 a trade).
If a combined bot passes, it is built into the EA as a demo setting. If not, the table is the answer and any
build of a failing setting needs Akhil's explicit yes after he has seen what it earns. Demo only. Research only.
