# A378: Akhil's own bot collection, re-tested with the corrected method (5 Dec 2026)

Akhil (5 Dec 2026) uploaded 12 files and said "use all of this and update with latest":
GoldTrend.mq5, ICT_RR_HYBRID_5ERS.mq5, RAJA_HHLL_FVG_EA.mq5 (+ the RAJA indicator), XAUUSD_ICT_Sweep_EA.mq5,
Fib_xauusd.pdf (Fib618_Continuation_V5), WakaWaka_EA.mq5, XAUUSD_EA_Architecture.md (twice),
XAUUSD_ICT_EA_strategy_spec.md, EA_XAUUSD_Phase5.zip, STOCK_INTRADY_BOT.zip.

What each file is:
- EA_XAUUSD_Phase5.zip: the 35-file EA our repo's EA grew from (same files minus CMixEngine and CMSNREngine).
- STOCK_INTRADY_BOT.zip: password-locked (15 files: app.py, broker.py, trader.py, login/token scripts). Not
  opened. Claude does not ask for or handle passwords; it also seems to hold broker login code.
- The six gold bots and the two design docs were first tested on 3 Dec (`drive-bots-standalone-2026-12-03.md`)
  on H1 bars only (plus 60 days of M15), and compared with a bot result that A375 has since shown to be wrong.
What is new here: (1) the simulator behind that test gets the no-edge check; (2) each bot runs on the timeframe
its own header names (M5 / M15) over 17 years of minute data instead of 60 days; (3) one fixed cost.
The uploaded code is not copied into the repo (no licence stated; `research/drive_bots_standalone.py` is our own
re-implementation of the rules from 3 Dec).

## 0. Pass rules (written and committed before any result)
Data: HistData M1 2009-03 to 2026-01 resampled to M5, M15 and H1; broker server time for session filters.
Cost $0.40/oz round trip, stress $0.80. Risk $30 a trade as on 3 Dec. Entries and exits as each bot defines them,
through `drive_bots_standalone.py` unchanged.
No-edge check first: every bot on real gold minute moves with random signs (2014–2021, M15 and H1, 3 seeds,
zero cost). The simulator is usable if the average R of each bot lies between −0.08 and +0.05.
Runs: GoldTrend M15 and H1; ICT Sweep H1; ICT RR Hybrid M5, M15 and H1; RAJA M15 and H1; Fib618 M5, M15 and H1;
Architecture doc (ATR-scaled, and the "loose" variant) H1. 13 runs = 13 trials (trials count 148 + 13 = 161).
PASS for a run: at least 300 trades; average R ≥ +0.05 after cost in both halves of its trades; average R > 0
at $0.80; profit above the average of 20 random-entry runs with the same stops and targets.
WakaWaka is not re-run: a no-stop martingale grid on FX crosses was shown on 3 Dec to breach E8 limits within
weeks and to lose 94% on the long run; nothing in the corrected method changes that.
If a run passes: holdout on 2004–2009 H1 (H1 runs) or a no-edge-checked EA port (M5/M15 runs) is the next step.
If none passes: say so; the bot stays as rebuilt in A376.
