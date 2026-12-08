# A451 Volume profile: accumulation box + POC (Akhil 8 Dec 23:28, reel "volume profile", Roman Savero, + the 4-shapes and footprint reels)

Research only, not investment advice.

## 0. What the reel shows and how it differs from A437

The Roman Savero frame: price drops, then trades sideways in a box (accumulation) with the POC (price with the most volume) as a dashed line inside it; price then leaves the box and runs. A437 already tested a *daily* D-shape breakout with a POC stop (about zero, fails). New here: (1) the box must be an **accumulation**, a range tighter than normal, not any day; (2) a **volume** profile from tick counts, not only time at price; (3) target = the box height (measured move), as the reel's run out of the box.

## 1. Rules (pushed before any result; trials 596 and 597; count was 595)

At every H1 close (server time):
- Box = the last 24 H1 bars. Accumulation when box high - box low <= 1.0 x ATR(14) of D1 (from completed days) and the POC lies in the middle third of the box (D shape = balance).
- Profile of the box from M1 closes in $0.50 bins. POC = fullest bin.
  - Trial 596: weight = minutes (time at price), M1 2009-2026.
  - Trial 597: weight = tick count per minute (A436 tick data, the closest thing to volume spot gold has), Jul 2021 - May 2026.
- Signal: this H1 close above box high = buy, below box low = sell. Entry next minute's open; stop at the POC; target = entry +/- box height; time exit after 24 h. Skip if stop < $1.50. After a signal, no new signal until 24 H1 bars later. Gates, spread $0.20, one trade at a time (A408 simulator).
- Pass (A401): at least 200 trades; average R above zero in both halves (596: split 1 Jan 2018; 597: split 1 Jan 2024), in the last two years, and at doubled spread ($0.40).
- A pass earns the money test: added to the A442 integrated brain (I1) on the five firms at 0.30%, passing only if mean paid rises with no more lost accounts; then EA code. A fail changes nothing.

## 2. Results (run 8-9 Dec 2026; rules pushed first in `775f547`)

**Trial 596 (time-at-price box, 2009-2026) passes; trial 597 (tick-volume box, 2021-2026) fails.**

| Trial | Trades | Win | Avg R | Before split | After split | Last 2 yrs | Doubled spread | Pass |
|---|---|---|---|---|---|---|---|---|
| 596 time at price | 1,351 (1.5/wk) | 43.8% | +0.039 | +0.054 | +0.024 | +0.030 | +0.014 | yes |
| 597 tick volume | 380 | 41.8% | -0.020 | -0.026 | -0.014 | +0.029 | -0.040 | no |

Step 2 (money test, `research/volume_profile_money.py`, `reports/volume-profile-money-2026-12-08.json`): 596 added to the A442 integrated brain (I1), $10K at 0.30%, starts 2012-2023:

| Firm | I1 | I1 + volume profile | Pass |
|---|---|---|---|
| FTMO 1-Step | $981, 10 lost | **$1,301, 0 lost** | yes |
| The5ers High Stakes | $660, 0 | **$848, 0** | yes |
| FTMO 2-Step | $565, 0 | **$750, 0** | yes |
| The5ers Hyper Growth | $543, 9 | **$664, 8** | yes |
| E8 Pro | $316, 2 | $285, 3 | no |

- The edge per trade is small (+0.04R); the gain comes from adding a different, mostly uncorrelated trade stream. Trials now 597 here (+2 VWAP = 599).
- Earns EA code (A450) for every firm except E8, where it stays off.
