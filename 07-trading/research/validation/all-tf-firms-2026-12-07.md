# A438: the all-timeframes brain on every prop firm, with a one-at-a-time rule (rules written before any result)

Akhil, 7 Dec 2026 (01:19): "fix all the time frames and fix the brain and ml and quantitative final bot". Research only, not investment advice.

## 0. Rules

**The gap this closes:** A435 compared firms for v1.0.1, v1.0.1 + Williams and the trailing 12h buy, but not for the all-timeframes brain (A420: 12h, H4, H1, M30, M15, M5, news). The lower timeframes failed on E8 (A420, A422), largely through E8's 2% daily profit cap and clustered losses; FTMO and The5ers have no daily profit cap.

**The fix tested (aimed at clustered losses):** "one lower-timeframe trade at a time": an H1, M30, M15 or M5 signal is skipped while another H1/M30/M15/M5 trade is open (any side). 12h, H4 and news trades are unaffected. Applied to the trade list before the simulator, so the simulator itself is unchanged.

**Brains:** all-timeframes brain (A420 weights) with and without the one-at-a-time rule; also v1.0.1 + Williams + the lower timeframes with the rule ("everything") as the combination Akhil asked for.
**Firms and risks:** the A435 simulator and firms (E8 Pro, FTMO 2-Step, FTMO 1-Step, The5ers Hyper Growth, The5ers High Stakes), 0.30% and 0.50%, $10K, starts monthly Jan 2010 to Nov 2023, 3 years. 3 brains x 5 firms x 2 risks = 30 settings, trials 561 to 590.

**Pass rule:** a setting passes if it loses at most 10% of starts with nothing paid AND pays more on average than the best A435 setting on the same firm and risk with no more than 10% lost (the bar for that firm and risk). The overall pick is the passing setting with the highest mean paid.

**What ships:** the EA already trades every member (and the Williams breakout). A pick earns one demo preset with exactly its members, weights and risk (demo only), and its firm noted in the header; a firm preset waits for demo weeks. No pick: nothing changes.

## 1. Results (run 7 Dec 2026; section 0 pushed first in `6d4cffa`)

**Short answer: the lower timeframes earn a place only with the one-at-a-time rule and only next to v1.0.1 + Williams ("everything"), only at 0.30%, and only on firms without E8's daily profit cap. Three settings pass: FTMO 1-Step (mean $954 per $10K start in 3 years, 13 of 167 lost: the pick by the rule), The5ers High Stakes ($643, 0 lost) and FTMO 2-Step ($544, 0 lost). Without the one-at-a-time rule the all-timeframes brain loses 48 to 127 accounts everywhere. Nothing pays within 8 weeks.**

| Brain | Firm | Risk | Passed | Withdrew | Lost | Paid in 8 weeks | Mean paid | Bar (best A435 on that firm and risk) | Pass |
|---|---|---|---|---|---|---|---|---|---|
| all-timeframes | E8 Pro | 0.30% | 103 | 85 | 75 | 0 | $59 | $248 | no |
| all-timeframes | E8 Pro | 0.50% | 62 | 26 | 127 | 0 | $19 | $101 | no |
| all-timeframes | FTMO 2-Step | 0.30% | 97 | 96 | 48 | 0 | $275 | $428 | no |
| all-timeframes | FTMO 2-Step | 0.50% | 79 | 70 | 97 | 0 | $495 | $1,269 | no |
| all-timeframes | FTMO 1-Step | 0.30% | 116 | 110 | 54 | 1 | $632 | $870 | no |
| all-timeframes | FTMO 1-Step | 0.50% | 93 | 74 | 93 | 1 | $513 | $595 | no |
| all-timeframes | The5ers Hyper Growth | 0.30% | 101 | 87 | 80 | 0 | $262 | $483 | no |
| all-timeframes | The5ers Hyper Growth | 0.50% | 83 | 50 | 117 | 0 | $183 | $0 | no |
| all-timeframes | The5ers High Stakes | 0.30% | 110 | 80 | 50 | 0 | $367 | $536 | no |
| all-timeframes | The5ers High Stakes | 0.50% | 82 | 72 | 95 | 0 | $550 | $1,375 | no |
| all-timeframes, one at a time | E8 Pro | 0.30% | 133 | 92 | 8 | 0 | $45 | $248 | no |
| all-timeframes, one at a time | E8 Pro | 0.50% | 97 | 82 | 81 | 0 | $43 | $101 | no |
| all-timeframes, one at a time | FTMO 2-Step | 0.30% | 61 | 57 | 0 | 0 | $71 | $428 | no |
| all-timeframes, one at a time | FTMO 2-Step | 0.50% | 121 | 114 | 29 | 0 | $557 | $1,269 | no |
| all-timeframes, one at a time | FTMO 1-Step | 0.30% | 133 | 110 | 11 | 0 | $326 | $870 | no |
| all-timeframes, one at a time | FTMO 1-Step | 0.50% | 111 | 110 | 57 | 0 | $703 | $595 | no |
| all-timeframes, one at a time | The5ers Hyper Growth | 0.30% | 130 | 93 | 20 | 0 | $166 | $483 | no |
| all-timeframes, one at a time | The5ers Hyper Growth | 0.50% | 112 | 94 | 70 | 0 | $284 | $0 | no |
| all-timeframes, one at a time | The5ers High Stakes | 0.30% | 80 | 50 | 6 | 0 | $67 | $536 | no |
| all-timeframes, one at a time | The5ers High Stakes | 0.50% | 119 | 113 | 33 | 0 | $628 | $1,375 | no |
| everything, one at a time | E8 Pro | 0.30% | 149 | 145 | 4 | 0 | $227 | $248 | no |
| everything, one at a time | E8 Pro | 0.50% | 102 | 96 | 71 | 2 | $53 | $101 | no |
| everything, one at a time | FTMO 2-Step | 0.30% | 124 | 117 | 0 | 0 | $544 | $428 | yes |
| everything, one at a time | FTMO 2-Step | 0.50% | 128 | 123 | 40 | 0 | $984 | $1,269 | no |
| everything, one at a time | FTMO 1-Step | 0.30% | 140 | 137 | 13 | 0 | $954 | $870 | yes |
| everything, one at a time | FTMO 1-Step | 0.50% | 113 | 111 | 56 | 0 | $1,228 | $595 | no |
| everything, one at a time | The5ers Hyper Growth | 0.30% | 141 | 136 | 13 | 0 | $428 | $483 | no |
| everything, one at a time | The5ers Hyper Growth | 0.50% | 114 | 94 | 73 | 1 | $508 | $0 | no |
| everything, one at a time | The5ers High Stakes | 0.30% | 138 | 124 | 0 | 0 | $643 | $536 | yes |
| everything, one at a time | The5ers High Stakes | 0.50% | 131 | 126 | 41 | 0 | $1,132 | $1,375 | no |

### What was built
- EA: `inp_MixLowerOneAtATime` (default false) and `LowerBusy()`: an H1/M30 Donchian or M15/M5 pullback entry is skipped while another of them is open; tested in `tests/test_ea_williams.py` with the research rule `research/all_tf_firms.py::one_at_a_time`.
- `Demo_Everything_10K.set` (demo only): 12h, H4, news, Williams, H1, M30, M15, M5 at the A420 weights, one at a time, 0.30%, guard rails set to FTMO 1-Step $10K (3% daily, 10% max, no profit cap). The EA keeps the max loss static and does not enforce FTMO's Best Day rule.

### Limits
- 590 trials to date. The pick's margin over its bar is $84 a start; the two 0-lost settings are the safer readings. FTMO 1-Step's trailing loss limit is modelled in the simulator but not in the EA. Research only, not investment advice.
