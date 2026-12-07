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
