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

## 1. Results (5 Dec 2026)

**Short answer: the corrected simulator reproduces all 9 live trades to the cent, with 3 extra trades the live bot did not take. Run over 2009–2026 with the live rules, the old bot has no edge (about −0.02R a trade before any cost) and it lost in 2026.**

### 1a. Steps, in the order they happened
| Simulator | Trades in the week | Live trades reproduced (of 9) | Simulated but not live |
|---|---|---|---|
| A383 (entry rules only) | 25 | 5 | 20 |
| + sizing skip + gates as written in section 0 (first run, nothing else) | 16 | 6 | 10 |
| + three US releases, rejected limits, measured spread (see below) | 12 | 9 | 3 |

The last step was made after seeing the first run, so it is a diagnosis, not a blind test. What was added and why:
1. **More news.** The EA reads MT5's own calendar; our event file has only jobs, CPI and Fed days. Three more releases follow fixed rules and were added by rule for every month: ISM Manufacturing (1st business day, 10:00 New York), ISM Services (3rd business day), ADP (Wednesday before the first Friday, 08:15). In this week they fell on 1, 2 and 3 Dec, exactly where the unexplained differences were.
2. **Rejected limits.** MT5 refuses a buy limit above the market (or a sell limit below it). When a setup is placed late, after a gate reopens, price can already be through the level; the live bot gets no order, the old simulator filled it.
3. **Spread, measured from the live stop-outs:** trade 2 was stopped when the bid was $0.12 under the stop, trade 4 was not stopped when the bid was $0.27 under it. So the spread on this demo was between $0.12 and $0.27; $0.20 is used. A buy limit needs the ask, not the bid, to reach it.

With these, every live trade is in the list with the same strategy, entry, stop, target, exit and dollar result. The 3 extra trades are all fresh_v long 1h buys (30 Nov 18:20, 2 Dec 07:55, 2 Dec 20:00 server time); the likely cause is another calendar event or a spread spike the simulator cannot see. They add +$57.20, which is the whole gap between the simulated week (+$35.01) and the live week (−$22.19).

### 1b. Cost on this demo
All 9 live trades opened and closed exactly at their limit, stop or target price, with zero commission and a swap of $0.05–0.13 a night. The $0.40 a trade assumed in every earlier test is higher than what this demo charges. A real broker or prop firm will differ (A361).

### 1c. The same simulator over the long run (live gates, $0.20 spread, no commission, 2R target)

| Stream | Trades 2009–2026 | Win % | Avg R | Total R | Orders placed | Cancelled by a gate | 2026 trades | 2026 total R |
|---|---|---|---|---|---|---|---|---|
| fresh_v long 1h | 6,394 | 33.3% | -0.028 | -181.7 | 8,730 | 2,317 | 302 | -33.3 |
| fresh_v long 2h | 3,718 | 35.4% | -0.005 | -17.2 | 5,629 | 1,894 | 168 | -27.7 |
| fresh_v short 2h | 3,832 | 34.4% | -0.031 | -117.5 | 5,525 | 1,685 | 191 | +31.4 |
| fresh_v long 4h | 2,041 | 36.1% | +0.016 | +33.5 | 3,508 | 1,467 | 96 | -18.1 |
| qm long 1h | 835 | 35.8% | -0.057 | -47.8 | 2,854 | 2,000 | 39 | -7.3 |
| qm long 4h | 76 | 42.1% | -0.007 | -0.5 | 1,002 | 926 | 4 | -0.1 |
| qm short 1h | 895 | 36.4% | -0.013 | -11.6 | 2,847 | 1,947 | 39 | +3.9 |
| fresh_v long 12h | 594 | 40.4% | +0.164 | +97.6 | 1,347 | 753 | 24 | -4.2 |

Old live mix, seven streams together: 17,791 trades, -342.8R over 2009–2026 (-0.019R a trade), -51.2R in 2026.

### 1d. What the numbers say
1. **Akhil was right about the list.** A383's 25 was the entry rules alone; 16 of those trades could not have happened on the live account. The simulator now carries the live rules and matches the account.
2. **A gate cancels 27% to 92% of all orders before they fill, depending on the stream** (rollover every night, news, spike bars). The older simulator let them rest and fill later; that is where most of the phantom trades came from, and it affects every earlier limit-order result (A375–A383), including A376's numbers for the 12-hour sleeve.
3. **With live rules and no cost at all, the old mix is a coin flip slightly on the losing side.** One week of −$22 on 9 trades is what that looks like.
4. **The 12-hour buy sleeve is still the only positive stream** over 17 years with live rules, and still negative in 2026.

### 1e. Limits
- Nine trades in one week validate the mechanics, not the long-run numbers. The clean test is the next week of live trades, predicted before it is seen.
- The news list is still a stand-in for MT5's calendar; spread is one fixed number; the circuit breaker, daily caps and the EA+MSNR engine are not modelled.

Run again: `cd 07-trading && python3 research/live_gates.py /tmp/gold_m1_stitched.parquet` (about 4 minutes). Numbers: `reports/live-match-2026-12-05.json`. Research only, not investment advice.


## Correction, 5 Dec 2026 (A388)
The MetaQuotes-Demo export used for 2026 is stamped server time minus 2 hours, not UTC, so March–October 2026 bars were one hour off in this run. Re-run on the corrected clock: no verdict changed; 2026 figures moved (12-hour buys at 2R −7.4R instead of −4.2R; rebuilt-EA order handling −15.9R instead of −10.8R; old live mix −57.6R instead of −51.2R); the 9-of-9 live match (winter week) is unchanged. Details: `broker-data-backtest-2026-12-05.md` section 1a.
