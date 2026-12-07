# A442 Integrated brain: "everything, one at a time" + ML ensemble in one bot (Akhil 7 Dec 20:51)

## 0. Rules (committed before any result)

Reading: "retest and refund" read as "retest and refine". The ask: brain and ML combined in one bot, retested.

- Base B0 = A438 "everything, one at a time" (v1.0.1 + Williams + H1/M30/M15/M5, one lower-timeframe trade at a time).
- ML = A429 ensemble (LightGBM + XGBoost + ExtraTrees), walk-forward by year, cached predictions, no refit.
  Skill already shown: within-strategy AUC 0.5737 vs shuffled controls max 0.520. Williams trades have no ML score and are kept as they are.
- Window: challenge starts 2012-01-01 to 2023-11-30 (only years the ML never trained on). B0 is recomputed on the same window.
- Risk 0.30% (the A438 pick). Firms: the five in prop_firms.FIRMS, simulator unchanged.
- Trials 591-594 (running count was 590):
  - I1 ML gate on lower timeframes: drop a lower-timeframe trade when p < its walk-forward base rate b, then apply one-at-a-time.
  - I2 ML gate on every scored trade (p < b dropped), then one-at-a-time.
  - I3 ML sizing: weight x clip(p/b, 0.5, 1.5) on every scored trade, nothing dropped.
  - I4 I1 + I3.
- Pass (per trial and firm): lost <= B0 lost, mean paid > B0 mean paid, and in each half of the start dates (split at the middle start) mean paid >= B0's.
- Pick: the passing (trial, firm) with the highest mean paid. If none passes, the bot stays as it is and that is the answer.
- A pass does not ship by itself: the ML must then run inside the EA (ONNX), match the research probabilities, and go through the demo gate.

## 1. Result (run 7 Dec 2026, `research/integrated_brain.py`, `reports/integrated-brain-2026-12-07.json`)

Starts 2012-2023 (ML test years), $10K at 0.30%, 3 years each. Mean paid per start; lost = no payout and the account failed.

| Firm | B0 brain only | I1 ML gate, lower TF | I2 gate all | I3 sizing | I4 I1+I3 |
|---|---|---|---|---|---|
| FTMO 1-Step | $863, 13 lost | **$981, 10 lost, pass** | $486, 29 | $1,003, 15 | **$1,119, 13 lost, pass** |
| The5ers High Stakes | $563, 0 | **$660, 0, pass** | $262, 8 | $698, 2 | $761, 12 |
| FTMO 2-Step | $481, 0 | **$565, 0, pass** | $210, 2 | $608, 2 | $687, 2 |
| The5ers Hyper Growth | $460, 13 | **$543, 9, pass** | $249, 16 | $487, 18 | $583, 14 |
| E8 Pro | $248, 4 | **$316, 2, pass** | $146, 11 | $155, 8 | $235, 7 |

- Pick by the rule: I4 on FTMO 1-Step ($1,119 vs $863, same 13 lost, both halves better).
- I1 (ML skips weak lower-timeframe signals) is the only trial that passed on all five firms: more paid AND fewer or equal lost everywhere. Read: the ML's skill is real where it filters the noisy M5-H1 signals; gating the session trades (I2) hurts badly.
- I3/I4 sizing pays more but loses more accounts on 4 of 5 firms, so sizing is only for FTMO 1-Step.
- Still no payout inside 8 weeks on any firm (paid_8_weeks 0). Trials now 594: selection luck is possible; the demo gate decides.
- Not shipped yet: the ML has to run inside the EA (A443) and match these probabilities before the demo.
