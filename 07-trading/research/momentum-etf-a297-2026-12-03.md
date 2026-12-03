# A297 · Momentum ETFs on a ₹5–10k budget (3 Dec 2026) — paper research, not advice

Five NSE ETFs track the Nifty200 Momentum 30 index. Facts checked 3 Dec 2026 (rows in `00-hq/audit/facts.md`).

| ETF | Fund house | TER | Tracking error | Typical spread | First-year cost | Traded/day (60-day median, Yahoo) | Yahoo history from |
|---|---|---|---|---|---|---|---|
| HDFCMOMENT | HDFC | 0.30% | 0.22% | 13.2 bps | 0.43% | ₹56 lakh | 2023-10-17 |
| MOM30IETF | ICICI Prudential | 0.64% | 0.25% | 6.6 bps | 0.71% | ₹1.85 Cr | 2024-06-24 |
| MOMENTUM30 | Kotak | 0.58% | 0.24% | 17.1 bps | 0.75% | ₹30 lakh | 2026-07-30 |
| MOMENTUM | Aditya Birla Sun Life | 0.59% | 0.26% | 23.1 bps | 0.82% | ₹14 lakh | 2022-08-19 |
| MOMOMENTUM | Motilal Oswal | 0.72% | 0.44% | 15.1 bps | 0.87% | ₹34 lakh | 2025-03-03 |

Sources: justticks.in/etf/index/nifty-200-momentum-30 (TER + tracking error from AMFI, spread from NSE 5-minute data);
hdfcfund.com fund page (TER 0.30, AUM ₹100 Cr on 31 Oct 2026, inception 11 Oct 2022); etmoney.com MOM30IETF page
(TER 0.64, TE 0.25, AUM ₹513 Cr). Tickertape shows MOM30IETF TER 0.68% (older date): small disagreement, noted.
Yahoo's HDFCMOMENT history starts a year after the fund's launch, so Yahoo is missing early rows.

## Pick (rule written before the run)
Cheapest first-year cost among ETFs trading at least ₹25 lakh a day → **HDFCMOMENT** (0.43%).
For a ₹10k order every one of them is liquid enough; cost is what differs.

## Gate (`src/gate.py`, thresholds still pending C104)
| Run | Rule | Verdict | Why |
|---|---|---|---|
| HDFCMOMENT | tsmom, ma_filter | rejected | too young: 769 of 1,008 bars the walk-forward needs |
| MOMENTUM (stand-in, same index, oldest) | tsmom (T0037) | rejected | OOS Sharpe −1.74 vs buy-and-hold 0.11; 16 trades (< 30); fails 1–6 |
| MOMENTUM (stand-in) | ma_filter (T0038) | rejected | OOS Sharpe −2.02 vs 0.11; 18 trades; fails 1, 2, 3, 5, 6 |

Only one walk-forward year exists (2025–26; the index TRI fell 8.48% over the last year per HDFC's page), so this is thin evidence either way.

## Decision
**No tournament agent added.** The gate says no. Revisit when HDFCMOMENT has 1,008 Yahoo bars (about Oct 2027),
or sooner if the index's own history (niftyindices.com, from 2005) can be pulled in GitHub Actions for a longer test.
Raw output: `07-trading/reports/momentum-etf-a297-2026-12-03.json`. Code: `research/momentum_etf_a297.py`.
