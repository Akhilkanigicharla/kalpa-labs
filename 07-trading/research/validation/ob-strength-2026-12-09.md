# A462 Order-block strength levels (Akhil 9 Dec 13:22, reel image "Orderblock strength levels", Phantom PIP)

Research only, not investment advice. One still image (marked "AI content" on the post).

## 0. What the image says

A demand zone (last down candles before the move up) is graded by how price left it: **weak (+)** a slow move with a shallow retest, **normal (++)** a clear engulfing candle, **strong (+++)** an aggressive impulsive break. Supply is the mirror. The idea: trade the stronger zones. Order blocks without grading already failed on 4 Dec; the grading is the new part.

## 1. Rules (pushed before any result; trial 606 = the strong tier; count was 605)

H1 gold 2009-2026, ATR(14) of H1.
- Demand zone: bar k closes down; bar k+1 closes up above bar k's high (engulf/break). Zone = bar k's low to bar k's high.
- Strength from the 3 bars k+1..k+3: move = highest close of k+1..k+3 minus bar k's high. **Strong** = move >= 2.0 x ATR and all three close up; **normal** = engulfing with move 1.0-2.0 x ATR; **weak** = the rest.
- Trade the first return into the zone within 48 H1 bars after k+3 (an M1 low touches bar k's high): enter the next minute's open; stop = bar k's low - $0.10; target 2R; exit after 24 h. Zones that close below bar k's low before the return are dead. Supply: mirror.
- Skip if the stop is under $1.50. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401, strong tier only): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. Weak and normal are reported for comparison, not judged. A pass earns the money test; a fail changes nothing.

## 2. Result (run 9 Dec 2026; rules pushed first in `947c9c0`)

**The grading is real, but the strong tier fails the pass rule on the last two years.**

| Tier | Trades | Win | Avg R | Before 2018 | After 2018 | Last 2 yrs | Doubled spread |
|---|---|---|---|---|---|---|---|
| Strong (+++), trial 606 | 277 (0.3/wk) | 42.6% | **+0.211** | +0.254 | +0.178 | **-0.037** (39 trades) | +0.141 |
| Normal (++) | 1,872 | 36.6% | +0.047 | +0.052 | +0.044 | +0.040 | -0.006 |
| Weak (+) | 4,197 | 34.0% | -0.027 | -0.024 | -0.030 | +0.012 | -0.096 |

Read: stronger impulse = better zone, exactly the image claim (weak loses, strong makes +0.21R). Strong fails only the last-two-years check (39 trades, 33% wins, -0.037R), so by the pre-set rule it does not go in. Recheck after more data (a later pre-registered test, not a rule change now). Trials now 606. Bot unchanged.
