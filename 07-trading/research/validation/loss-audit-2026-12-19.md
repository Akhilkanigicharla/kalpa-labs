# A500: where the gold bot loses (19 Dec 2026)

Akhil, 19 Dec: "if you get one successful trade you are losing 4 trades, that's why we are -250".
Research only, demo account only, not investment advice.

## 1. The demo account itself (EA log + MT5 terminal journal, read-only)

| Period | Bot | Closed trades | Wins | Net |
|---|---|---|---|---|
| 27 Nov - 9 Dec | old MSNR bot (v1.2) | 19 | 4 (21%) | -$177.44 |
| 10 Dec - 18 Dec | v1.4 to v1.7 | 6 | 3 (50%) | -$29.70 |
| total | | 25 | 7 (28%) | -$207.14 |

- Balance $10,000.00 -> $9,822.56 on 10 Dec (exactly the old bot's -$177.44) -> $9,792.67 now.
  Equity $9,805.65 with one Williams breakout sell (0.01 lot, 18 Dec 09:01 UTC) still open at the weekend close.
- Old bot: avg win +$42.39, avg loss -$23.13, profit factor 0.49. Its MSNR H1/H2/H4 limit setups put orders at the
  same price levels on H1 and H2 together, so a bad level lost two or three times. These setups have weight 0 in v1.7.
- Since 10 Dec: EMT M5 +$14.80, +$2.49, +$3.08; Volume profile H1 -$20.29, -$12.69, -$17.09 (all three closed by the
  24-hour timer; the 16 Dec one reached about +1.7R first). Six trades say nothing yet about v1.7.

## 2. v1.7 replayed (research/loss_audit_v17.py, OANDA 1-minute gold 2009 - 11 Dec 2026, 0.20 spread, stress 0.40)

Sized on a fixed $10K like the demo (no compounding), 2x min-lot rule, $150 day stop, 2% open-risk cap:
14,096 trades (4.9 a day), win 27.5%, +$0.96 a trade, profit factor 1.15 (1.08 at double costs), +$13,484 over
2016-2026, worst drawdown $3,018. Losing years: 2018 (-$2,253), 2021 (-$836). Last 12 months PF 1.50.
The bot is built to win about 1 trade in 4, with wins about 3x the losses; win rate alone is the wrong yardstick.

Per setup, 2016-2026 on $10K (trades, $, PF): EMT M5 748, -$1,019, 0.72 (win 78.5%, avg win $6.46, avg loss -$32.74
in the compounding run); Volume profile H1 808, +$921, 1.10; Donchian H1 1,433, +$583, 1.06; Donchian M30 2,506,
+$1,060, 1.08; Pullback M5 3,752, +$1,412, 1.14; Pullback M15 2,600, +$2,621, 1.20; Williams 1,404, +$3,496, 1.20;
Donchian H4 191, +$1,349, 1.55; MSNR H12 360, +$1,611, 1.32; News drift 107, +$597, 1.40; Order block 187, +$853, 1.33.

## 3. Fixes tested the same way ($10K fixed)

| Version | Trades | $ 2016-26 | PF | PF 2x costs | Max DD | 2016-20 PF | 2021-24 PF | 2025+ PF | Last 12m $ / PF |
|---|---|---|---|---|---|---|---|---|---|
| v1.7 now | 14,096 | 13,484 | 1.15 | 1.08 | 3,018 | 1.14 | 1.12 | 1.25 | 3,341 / 1.50 |
| no EMT | 13,348 | 14,504 | 1.17 | 1.11 | 2,987 | 1.14 | 1.14 | 1.29 | 3,453 / 1.58 |
| no EMT, VP 72 h exit | 13,305 | 14,320 | 1.16 | 1.10 | 3,037 | 1.14 | 1.15 | 1.26 | 3,197 / 1.50 |
| no EMT, no VP | 12,537 | 13,670 | 1.18 | 1.11 | 3,104 | 1.14 | 1.16 | 1.33 | 3,232 / 1.64 |

EMT off is better or equal in every period and under double costs. Volume profile exit options alone (R a trade,
1,200-1,350 trades): 24 h 0.026, 48 h 0.057, 72 h 0.065, 10 days 0.051, breakeven at +1R 0.020 / 0.038; none
helps the whole mix, so VP stays as it is.

## 4. Live vs replay

- The replay data ends 11 Dec 2026, so 14-18 Dec cannot be replayed yet.
- From 17 Dec 14:54 server to the weekend close, the live log has no Donchian H1/M30 or Pullback M15/M5 line at all
  (no signal, ML check or skip). These four setups are 73% of the replay's trades. Next: find whether that is the
  market (no H4 trend / no breakout) or a fault, once December prices are available.
- The compounding replay grows to about $36K by Dec 2026 and then takes 0.01-lot trades the $9.8K demo skips; the
  fixed-$10K numbers above are the ones to compare with the demo.

## 5. Reconciled with PR 129 (one replay, same data and costs, run 50440268533)

PR 129's baseline is the compounding account (+$26,365); section 3 is the fixed $10K one. Same trade list, both ways:

| Account model | Version | Trades | $ 2016-26 | PF | $ / PF at 2x costs | Worst drop $ | Worst drop % of peak | Last 12m $ |
|---|---|---|---|---|---|---|---|---|
| compounding | v1.7 | 14,828 | 26,365 | 1.19 | 18,386 / 1.13 | 4,492 | 27.6% | 10,443 |
| compounding | no EMT | 14,091 | 27,998 | 1.21 | 21,239 / 1.15 | 4,813 | 27.4% | 10,437 |
| fixed $10K | v1.7 | 14,096 | 13,484 | 1.15 | 7,256 / 1.08 | 3,018 | 23.9% | 3,341 |
| fixed $10K | no EMT | 13,348 | 14,504 | 1.17 | 9,451 / 1.11 | 2,987 | 23.3% | 3,453 |

- Both runs agree: EMT off adds $1,633 (compounding) or $1,020 (fixed) and raises the profit factor.
- The deeper $ drop without EMT ($4,813 vs $4,492) is from the compounding account being bigger when that drop came;
  as a share of the peak balance it is slightly smaller (27.4% vs 27.6%), and on the demo's fixed size it is smaller in $ too.
- Not better everywhere: compounding last 12 months is equal ($10,437 vs $10,443), and some single years are a little lower
  (fixed $10K 2022: $1,723 vs $1,747; compounding 2019: $1,063 vs $1,137).
- Either way the worst drop is about a quarter of the peak balance; that is the size of loss this bot can have on the way.
