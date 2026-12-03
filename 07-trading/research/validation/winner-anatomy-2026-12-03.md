# A362: winner anatomy of the final E8 bot, Fib618 and RAJA (3 Dec 2026)

Akhil asked: "check all the positive trades and why they are positive, check ours does it do the same, check the
strategy behind every successful trade and enhance our code accordingly."

Research only, not investment advice. Code: `07-trading/research/winner_anatomy.py`. Numbers:
`07-trading/reports/winner-anatomy-2026-12-03.json`. Tests: `07-trading/tests/test_winner_anatomy.py`.

## 0. Pre-registration (written BEFORE any candidate rule was tested)

Mining winners after the fact overfits: any filter that removes the losing trades of a known sample looks good on
that sample. The guard is a split and a pass rule fixed in advance.

**Data and split**
- 2-year: GC=F 1h, 2024-07-01 to 2026-11-20, the final E8 engine (`final_e8.py` settings, unchanged). In-sample (IS)
  = trades closing before the time midpoint (same split as A360); out-of-sample (OOS) = after it.
- 21-year: XAU/USD 1h 2004-2025 (`long_history_test.gold`), the R-based harness (`btc_test.trades`, 0.30% x weight).
  IS = entries 2004-2014, OOS = entries 2015-2025.

**How candidates are chosen (IS only, automatic, at most 6)**
1. Features per trade (all causal, as of the entry bar's open): strategy, family (fresh_v / qm / EA), side,
   session, 3-hour UTC block, weekday, ATR regime (H1 ATR14 / median of the previous 500 bars), H4 trend
   (close vs EMA50) aligned or against, D1 trend (close vs EMA20) aligned or against, distance of entry to the
   nearest MSNR H4 level on the trade's side (in ATR), stop size (as a fraction of price, so 2004 and 2026 compare),
   news day, result of the previous closed trade.
2. A **drop rule** is a candidate if its bucket has n >= 30 in BOTH IS sets, average R < 0 in BOTH, and the 2y IS
   95% upper bound of average R < +0.05R. Ranked by the sum of the two IS t-statistics (most negative first).
3. A **size-up rule** is a candidate if a strategy now at weight 0.5 has IS average R > 0 with a 95% lower bound
   > 0 in BOTH IS sets; it is raised to weight 1.0 (still 0.30% per trade, same 2% open-risk cap; no risk limit
   is raised). At most 1 size-up rule.
4. At most 5 drop rules + 1 size-up rule. If nothing qualifies, nothing is tested and the bot stays as it is.

**Pass rule (all must hold)**
- P1 OOS profit: 2y OOS net > base AND 21y 2015-2025 profit > base.
- P2 risk: 2y full-period worst day and worst drop not worse than base (<= $1 rounding), AND 21y OOS worst drop not
  worse than base.
- P3 2x costs: 2y net at 2x costs with the $9,300 floor switched off > base at 2x costs (floor off; A360 showed the
  floor makes the 2x run a path accident), AND 21y OOS profit at 2x costs > base at 2x costs. The floor-on 2x
  result is reported too.
- P4 robustness: for a rule with a numeric threshold, both the -25% and +25% versions also pass P1. Rules with no
  number (a category) are marked "n/a".
- P5 years: better than base in >= 60% of the 11 OOS years 2015-2025 (>= 7 of 11).
- P6 deflated Sharpe (Bailey and Lopez de Prado): on 2y daily P&L, the rule's DSR > base DSR, with the trial count =
  A360's 31 + every run in this study (candidates and their +-25% versions), and the variance of Sharpe across all
  of those trials.

A rule that passes is written below as an MQL5 **proposal only**; nothing in `07-trading/ea/` is changed.

## 1. Results (run after section 0 was written)

Baseline reproduced exactly: 2,201 trades, +$8,696, worst day -$174, worst drop $503 (2y); 21y 26,263 trades.
Win = r > +0.05R. 95% intervals: Wilson for win rate, normal for average R.

### 1a. Why our winners win
1. **Winners are the trades that reach the 2R target.** 2y: 802 target exits at +1.93R against 1,153 stop exits at
   -1.08R; win rate 42%. The edge comes from the 2:1 payoff, not from a high hit rate. Winners are held a median of
   8 h, losers 4 h (21y: 10 h vs 5 h). Losers get stopped out quickly.
2. **The strongest signal is the previous trade of the same strategy.** After a win the next trade averages +0.36R
   (2y n=866, CI 0.27 to 0.46, +$9,465; 21y n=10,126, +0.36R). After a loss it averages +0.02R (2y, CI -0.06 to
   0.09, -$819) or +0.08R (21y, CI 0.055 to 0.10). Wins come in clusters, like trends do. The bot already uses this:
   1.5x size after a win, 0.75x after a loss. After-loss trades are still positive over 21y, so dropping them is not
   justified, and the 2y in-sample half did not flag them either.
3. **Nearly all the profit comes from the fresh_v family**, about $8,240 of the $8,696 (+0.17R; 21y +0.21R). The qm
   family is close to flat on 2y (+0.03R; qm short 1h -0.11R, -$170) but positive on 21y (+0.08R). EA+MSNR: +$264.
4. **Context does not separate winners from losers.** H4 trend aligned 0.17R vs against 0.14R (21y 0.19 vs 0.18).
   Same for D1 trend, ATR regime, distance to the MSNR level, stop size and news day: the intervals overlap, and
   winner and loser medians are almost the same. Every session is positive.
5. **The best session and weekday change between datasets** (best session: 2y Asia, 21y NY afternoon; best weekday:
   2y Tuesday, 21y Friday), so they are noise. No in-sample bucket with n >= 30 lost money on 2y, so no drop rule
   qualified.

### 1b. Fib618 and RAJA
- Neither shows a stable mechanism. On 2y no bucket (trend, session, ATR, level, weekday) has an interval above 0.
  On 21y almost every bucket is negative (Fib618 -0.13R, -$9,559; RAJA -0.07R, -$1,295). Fib618's 2y +$879 sits at
  the top 5% of random entries (A-bots report); RAJA's +$178 is beaten by 35% of random seeds.
- **Overlap** = same side, entry within 2 h of one of our trades:

| | Their winners | Their losers | Chance | Same day + same side (winners) |
|---|---|---|---|---|
| Fib618 2y / 21y | 45% / 49% | 35% / 47% | 31% / 37% | 85% / 94% |
| RAJA 2y / 21y | 43% / 47% | 44% / 55% | 31% / 37% | 93% / 96% |

  On almost every day one of their winners happens, we are already trading in the same direction. Their winners are
  not a separate move that we miss, and their losers match our trades just as often.

### 1c. Candidates (pre-registered procedure)
Only 1 qualified: **C1 = MSNR fresh_v long 4h weight 0.5 -> 1.0** (2y in-sample +0.36R, CI 0.12 to 0.61; 21y in-sample
+0.28R). No drop rule qualified.

| Check | Base | C1 | Pass |
|---|---|---|---|
| P1 2y OOS net / 21y OOS | $3,329 / $60,699 | $3,331 / $66,425 | yes |
| P2 worst day / worst drop (2y) | -$174 / $503 | -$191 / $630 | **no** |
| P3 2x cost floor off / 21y 2x OOS | $4,081 / $42,034 | $4,448 / $47,106 | yes |
| P4 +-25% | | n/a (no numeric threshold) | n/a |
| P5 OOS years better | | 10 / 11 | yes |
| P6 DSR (32 trials) | 0.9907 | 0.984 | **no** |

**Verdict: C1 fails. No change to the bot.** Most of its gain lands in-sample (2y OOS only +$2). It also adds risk:
worst day and worst drop both get worse.

At 2x costs with the floor on, the base hits the $9,300 floor (-$705 after 401 trades), as A360 found. C1 does not
hit it (+$4,448), but with the floor off the gap is only $367, so this is the floor's path luck and not a real edge.

### 1d. Live demo
6 trades, 2 wins, net -$9.48. The 95% interval for that win rate is 10% to 70%, so 6 trades cannot confirm or
reject the 42% backtest rate.

## 2. MQL5 change
None. No rule passed. `07-trading/ea/` is unchanged.
