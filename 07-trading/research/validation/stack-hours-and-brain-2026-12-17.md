# A497 + A498: more trades a day, and is the ML brain up to date? (17 Dec 2026)

Asked by Akhil, 17 Dec: "bot need to take swing and intraday both not only one, unlimited trades within risk and reward
according to the time zones and according to the limit" and "does our ML brain is up to date ... make it as human as
quant and best model out there". Demo only. Research only, not investment advice.

## A497: stacking and entry hours (research/stack_hours_v17.py, workflow run 50059285809)

v1.6 already runs swing (H4, H12, daily) and intraday (H1, M30, M15, M5) setups side by side. Two rules still held the
four lower trend setups back: one trade per setup at a time, and no entries after 15:59 server time (New York
afternoon). Replayed 2016 to today on OANDA 1-minute prices, $10K, sized on the running balance, 0.30% risk x the v1.5
weights, min-lot skip, $150 day loss stop, 2% open-risk cap. The four lower lists are rebuilt on OANDA prices, so the
fair baseline is the "up to 1, hour 15" row (the v1.6 research-list row differs because those lists came from the
MetaQuotes history and the full news file; here payroll Fridays and the ISM/ADP dates stand in for the news file).

| Per setup / last entry hour | Trades a day | Win | Profit | Worst drawdown | Worst day |
|---|---|---|---|---|---|
| 1 / 15 (v1.6 now) | 3.16 | 31.7% | +$18,630 | $3,394 | -$296 |
| 1 / 23 | 3.51 | 32.1% | +$19,269 | $3,121 | -$296 |
| **2 / 23 (v1.7 pick)** | **5.17** | 27.5% | **+$25,452** | **$4,478** | -$376 |
| 3 / 23 | 6.38 | 25.3% | +$34,627 | $6,556 | -$484 |
| 5 / 23 | 7.96 | 22.9% | +$41,802 | $9,247 | -$560 |

v1.7 (2 per setup, any hour) is better than v1.6 in 8 of 11 years; worse in 2016 (+$516 vs +$1,267), 2018 (-$2,697 vs
-$1,374) and 2021 (-$1,542 vs -$491). Picked because profit rises more than drawdown (+37% vs +32%); 3 per setup
almost doubles the drawdown and 5 per setup nearly triples it. Not modelled: the A443 tree gate.

EA change: inp_MixMaxPerSetup (default 1) lets Donchian H1/M30 and pullback M15/M5 hold up to that many trades of the
same setup; a closed bar's exit is applied to every stacked trade. Preset Demo_v17_stack_10K.set = v1.6 +
inp_MixMaxPerSetup=2 + inp_DonchLastEntryHour=23.

## A498: ML brain bake-off (research/brain_refresh.py, workflow run 50059562056)

The live brain was fitted on 12 Dec; its trade labels end 24 Nov to 4 Dec 2026 and it does not retrain by itself.
Rule written before the results: a model replaces it only with more money and no larger drawdown on 2016 on AND on
2025-2026. Walk-forward, the EA's use (block News drift and EMT M5 below the setup median).

| Model | 2016 on profit / drawdown | 2025-2026 profit / drawdown | AUC blocked setups (2016 on / 2025-26) |
|---|---|---|---|
| Logistic, all years (live) | $8,991 / $868 | $1,885 / $868 | 0.640 / 0.580 |
| Logistic, last 3 years | $8,765 / $921 | $2,018 / $775 | 0.613 / 0.577 |
| Logistic, recent years weigh more | $8,950 / $1,026 | $1,900 / $853 | 0.625 / 0.579 |
| LightGBM | $8,502 / $896 | $2,143 / $702 | 0.648 / 0.627 |
| LightGBM + logistic | $8,461 / $834 | $1,977 / $705 | 0.655 / 0.626 |
| No brain | $5,815 / $1,582 | $1,775 / $1,079 | - |

No model passes the rule: the live logistic brain stays. LightGBM ranks trades better on 2025-2026 and made more there,
but less over 2016 on; it is the one to watch when the labels are refreshed. (A426/A429 found the same on 6 Dec: better
grading, not more money.) Next: rebuild the trade lists with the newest prices every week so the brain has fresh
labels, then rerun this bake-off.
