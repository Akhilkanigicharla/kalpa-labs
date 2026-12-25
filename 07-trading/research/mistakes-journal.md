# Gold brain mistakes journal (2026-12-25)

Written by research/quant_ml_mistakes.py from v2.0's trades since 2017 (replay, stress costs). The advisory desk reads it before each trade; a change to the bot needs Akhil's yes.

## Where the brain loses (100+ trades, average R below 0)

| Lens | When | Trades | Win | Avg R | R total |
|---|---|---|---|---|---|
| volatility | wild | 4772 | 23% | -0.026 | -122.7 |
| side | sell | 4923 | 24% | -0.008 | -38.8 |
| session | overlap | 3709 | 27% | -0.004 | -13.4 |

## Where it earns most

| Lens | When | Trades | Win | Avg R | R total |
|---|---|---|---|---|---|
| side | buy | 6996 | 25% | +0.164 | +1147.5 |
| news | no news near | 11917 | 25% | +0.093 | +1107.8 |
| H1 FVG in the way | no | 9518 | 24% | +0.112 | +1062.2 |
| Asian range | inside | 4701 | 20% | +0.185 | +868.4 |
| volatility | calm | 3736 | 26% | +0.226 | +845.0 |
| 4H structure | with trade | 10196 | 23% | +0.081 | +825.6 |
