# Exit brain the EA runs live (A573, 24 Dec 2026)

Simulated test, not demo results. Script research/exit_brain_export.py, GitHub run 51595514061 (commit 3dbf717).
Same data and method as exit-brain-2026-12-24.md, but only features the EA works out itself at entry (no per-setup
track record, which the EA can't see for the rule it didn't pick). 150 trees, one fixed setting, not tuned on test years.

| Walk-forward 2018-2026 (10,871 trades) | Profit | Double costs | Worst drop | Losing years | Profit->loss trades | Winners cut near zero |
|---|---|---|---|---|---|---|
| A Akhil rule alone | 2,045 | -1,782 | 2,333 | 5 | 53 | 823 |
| B v2.2 alone | 9,874 | 6,047 | 2,053 | 2 | 2,530 | 1 |
| Live brain picks A or B | 5,303 | 1,475 | 2,170 | 3 | 671 | 544 |

Brain beats B in 3 of 9 years. Picks A on about 72% of trades. Final model trained on all trades, exported to
ea/phase5/EA_XAUUSD/Execution/CExitBrainModel.mqh; tests/test_ea_v23_brain.py checks 25 parity vectors.
Demo preset: Demo_v23_brain_10K.set (Akhil's pick 24 Dec: "this decision depend to ml brain"). Way back: Demo_v22b_akhil_10K.set.
