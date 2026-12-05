# A384: the simulator checked against the live account (5 Dec 2026)

Akhil sent the MT5 history of the demo account for 30 Nov–4 Dec 2026: 9 closed trades, balance 10,000 → 9,977.45.
A383's list had 25 simulated trades for the same days. He is right to call that out. This item finds out why and
fixes the simulator from the EA's own source, then measures the fix against his 9 trades.

## The 9 live trades (from the screenshots; server time; all 0.01 lot)
| # | Code | Stream | Side | Opened | Entry | Stop | Target | Closed | Exit | USD |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | m5 | fresh_v short 2h | sell | 30 Nov 10:00:15 | 3656.29 | 3687.18 | 3596.04 | 1 Dec 03:28:34 | 3596.04 | +60.25 |
| 2 | m5 | fresh_v short 2h | sell | 1 Dec 04:36:16 | 3614.44 | 3641.11 | 3562.25 | 1 Dec 05:58:39 | 3641.11 | −26.67 |
| 3 | m5 | fresh_v short 2h | sell | 1 Dec 21:52:25 | 3614.44 | 3643.48 | 3557.73 | 2 Dec 15:15:26 | 3643.48 | −29.04 |
| 4 | m5 | fresh_v short 2h | sell | 3 Dec 03:54:50 | 3656.29 | 3679.16 | 3611.39 | 3 Dec 08:42:34 | 3679.16 | −22.87 |
| 5 | m2 | qm short 1h | sell | 3 Dec 03:54:58 | 3660.08 | 3671.27 | 3637.90 | 3 Dec 04:03:54 | 3671.27 | −11.19 |
| 6 | m4 | fresh_v long 2h | buy | 3 Dec 04:19:49 | 3656.29 | 3632.65 | 3703.58 | 3 Dec 12:00:17 | 3703.58 | +47.29 |
| 7 | m1 | qm long 1h | buy | 3 Dec 08:02:38 | 3645.98 | 3635.96 | 3666.02 | 3 Dec 08:24:38 | 3666.02 | +20.04 |
| 8 | m0 | fresh_v long 1h | buy | 3 Dec 20:13:20 | 3743.50 | 3714.49 | 3801.51 | 4 Dec 04:35:58 | 3714.49 | −29.01 |
| 9 | m4 | fresh_v long 2h | buy | 3 Dec 22:11:46 | 3754.87 | 3723.88 | 3816.86 | 4 Dec 04:06:38 | 3723.88 | −30.99 |
Sum −22.19, swaps −0.36, balance change −22.55: the screenshots add up.

## First look, before any change to the simulator
A383's list reproduces live trades 1–5 to the cent (entry, stop, target, and times within minutes): every sell.
It has 6's level but at a later time, and it misses 7, 8 and 9. It also shows 12 buys the live bot never took.
What the EA source says (CMixEngine.OnTick, old version): "resting limit orders are cancelled the moment the gate
closes (rollover, news, spike, spread, circuit breaker, weekend cut ...), checked each second". The simulator
keeps a limit order for its full wait (20 bars). So in the simulator an unfilled buy limit can block its strategy
for a day or two and then fill late; in the live bot it is cancelled within hours, the strategy is free again and
takes the next setup. All 9 live trades filled within 4 hours of being placed.

## 0. What is changed and how it is judged (written before the new simulator is run)
New simulator `research/live_gates.py`, 1-minute resolution, rules taken from the EA source and its defaults, not
fitted to the 9 trades:
- gate closed in: rollover 23:50–00:20 server time; ±120 minutes around high-impact US news (our 637-event file
  stands in for the MT5 calendar the EA reads); the 15 minutes after an M15 bar wider than 3 × ATR14(M15);
  Friday 20:00 GMT to Monday 08:00 GMT;
- a pending limit is cancelled when a gate closes or after wait × bar length; a setup whose bar closes while the
  gate is shut is placed when it opens if that bar is still the last closed bar; one pending or position per
  strategy; exits at stop / target / time limit as before;
- sizing skip for the live comparison: no order when 0.01 lot would risk more than 1.5 × $30 × strategy weight.
Not modelled (no data): spread spikes, the circuit breaker, daily loss/profit caps, the EA+MSNR engine.
Judged by: how many of the 9 live trades it reproduces (same strategy, entry within $0.10, opened within 15
minutes) and how many trades it shows that the live bot did not take. Reported whatever the count is.
Then, with the same simulator: 10 Jan–4 Dec 2026 and 2009–2026 for the seven old-mix streams and the rebuilt
12h sleeve (no sizing skip there, results in R). Research only, not investment advice.
