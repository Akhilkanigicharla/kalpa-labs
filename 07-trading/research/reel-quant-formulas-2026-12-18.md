# Reel check: quant-formulas-trading Claude Code plugin (18 Dec 2026 IST)

Research only, not investment advice. The gold bot, its server, presets and EA are unchanged.

## What the reel is
Facebook reel sent by Akhil (18 Dec, 02:14 IST), posted by a page that reposts tool videos (Bhupesh Thukral, 151 reactions, 66 comments). Opened logged out in the cloud browser, caption and frames read. It promotes one free tool, credited in the caption: **DipperPol/quant-formulas-trading** (MIT). Not a paid ad; "Comment DESK and I'll send you the link" is engagement bait (the link is already in the caption).

Frames: (1) an 8-panel chart of "desks"; (2) "AI often just guesses" an illustrated wrong Kelly formula; (3) the 8 desks: sizing, options (Black-Scholes), risk, volatility (Parkinson), market making, execution, stat arb, portfolio (Black-Litterman); (4) `/plugin install quant-formulas-trading --marketplace DipperPol/quant-formulas-trading`, then `/quant-report SPY TLT GLD` (example output, marked "illustration"); (5) "Comment DESK".

## Checked at the source (18 Dec 2026)
| Claim | Found | Verdict |
|---|---|---|
| Free, MIT | `LICENSE` MIT; deps numpy + scipy only | true |
| 49 formulas, one function each | 49 functions in `quantdesk/` | true |
| "each one tested" | 42 tests; 6 functions are never called by name in them (vwap, as_optimal_spread, order_book_imbalance, calmar, expected_max_sharpe, variance_risk_premium) | overstated |
| Formulas correct | Read against the papers: Kelly (1956), BSM call 100/100/1y/5%/20% = 10.4506 (Hull), PSR/DSR (Bailey and Lopez de Prado 2012/2014) same as ours, Avellaneda-Stoikov (2008) reservation price and spread | textbook, matches |
| Maturity | created 10 Dec 2026, one push the same day, 177 stars, 40 forks, one empty issue, no pull requests | new, unproven |
| Owner | only other repo `astra-6.3-unlocked`: described as a "GPT-6.3 jailbreak" prompt | trust signal: weak |
| Plugin safety | no hooks, no network code in the library; but `/quant-report` and the skill tell the agent to pip-install the package from GitHub and `yfinance` ("install it if missing") | conflicts with our install rule |

Its own test suite was not run here (blocked as running unreviewed outside code); the formulas were read line by line instead.

## Against what Kalpa already has
| Reel item | Kalpa today | Verdict |
|---|---|---|
| PSR, DSR, expected max Sharpe | `src/metrics.py` (same formulas, plus PBO) gates every bot change | in use; now pinned to reference numbers (below) |
| Kelly | book-ideas check (3 Dec): full Kelly 8.0% a trade, bot risks 0.30% | in use as a check only |
| Volatility targeting (vol_target_weight) | B6 vol-managed sizing tested 3 Dec on bot trades | failed, not used |
| Time-series momentum | B1 tested 3 Dec | done |
| Range volatility (Parkinson, Garman-Klass), EWMA, GARCH | brain features `atr_ratio`, `day_range` already carry range volatility | nothing new for the bot |
| Hurst, OU half-life, Kalman hedge | no mean-reversion pair to trade on MT5 gold | not applicable |
| Options, market making, execution, risk parity, Black-Litterman | a single gold CFD on a retail demo; b7 gives no tips to others | not applicable |
| `/quant-report` on any ticker | would be a trade-analysis tool for others; SEBI rule 4 | not for sale |

## What changed
- `07-trading/tests/test_metrics_reference.py` (28 checks): our PSR, DSR and expected max Sharpe are now pinned to outside numbers, not only "goes the right way": the False Strategy Theorem paper's 3.26 for 1,000 trials (Bailey and Lopez de Prado, Amer. Math. Monthly 128(9), 2021, section 5), Python's own `statistics.NormalDist`, and PSR worked by hand on skewed, fat-tailed bot-like returns. All pass on the current code: our gate math was already right.
- No plugin installed, no code copied, bot unchanged.

A note kept for the record: a guard test for a negative PSR denominator was tried and dropped. With moments taken the same way, kurtosis >= skew^2 + 1, so 1 - g3*SR + (g4-1)/4*SR^2 >= (1 - g3*SR/2)^2 >= 0; the case cannot occur, so it is not a flaw in either library.

## Sources
- https://github.com/DipperPol/quant-formulas-trading (read 18 Dec 2026, commit 1c143fb)
- https://escholarship.org/content/qt95t7k79q/qt95t7k79q.pdf (False Strategy Theorem, E[max SR] 3.26 at K = 1000)
- https://endgame-ml.readthedocs.io/en/latest/_modules/endgame/utils/sharpe.html (third independent PSR/DSR implementation, same formulas)
