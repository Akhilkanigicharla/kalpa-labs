# Trading Lab reading list (A119)

Paper trading and research only. This page is a study list for Akhil's own learning and for our own backtests on NSE daily data. It gives **no tips and no live-trade advice** to anyone (SEBI): nothing here says what to buy or sell.

Starting point: [wangzhe3224/awesome-systematic-trading](https://github.com/wangzhe3224/awesome-systematic-trading) (a curated list; we only link to it and copy nothing from it, so its own licence does not matter to us; the roadmap calls it MIT, not re-checked on 5 Dec 2026 because the GitHub API is closed to this session).

## How the licences were checked (5 Dec 2026)

Two sources per library:
1. **Live test:** `pip download --no-deps <package>` today, then read the `LICENSE` file shipped inside the package (for qlib: the PyPI licence classifier, because no package builds for Python 3.13).
2. **PyPI metadata** fetched today (`https://pypi.org/pypi/<package>/json`), checked against our earlier repo scan `07-trading/research/deep-scan-v2.md` (dated GitHub table).

What the licence means for us (CLAUDE.md rule 3): MIT / Apache-2.0 / BSD can be used and copied with credit. LGPL only as an unmodified library. GPL / AGPL never copied into anything sold; fine to run privately for our own research. "Commons Clause" forbids selling the software or a service built mainly on it.

## 8 backtesting libraries

| # | Library | Link | Licence (checked 5 Dec 2026) | Version seen | Use for us |
|---|---|---|---|---|---|
| 1 | bt | [pmorissette/bt](https://github.com/pmorissette/bt) | MIT | 1.4.1 | **Use.** Daily/weekly allocation backtests (momentum ETFs, monthly rebalance). |
| 2 | quantstats | [ranaroussi/quantstats](https://github.com/ranaroussi/quantstats) | Apache-2.0 | 0.0.86 | **Use.** Tear-sheets and risk numbers (drawdown, Sharpe) for any result. |
| 3 | zipline-reloaded | [stefan-jansen/zipline-reloaded](https://github.com/stefan-jansen/zipline-reloaded) | Apache-2.0 | 3.2.1 | Learn. Event-driven engine; needs a custom NSE data bundle, heavy for our size. |
| 4 | qlib | [microsoft/qlib](https://github.com/microsoft/qlib) | MIT | 0.9.7 (PyPI `pyqlib`) | Learn. Factor research platform; heavy, and no wheel for Python 3.13 today. |
| 5 | vectorbt | [polakowo/vectorbt](https://github.com/polakowo/vectorbt) | Apache-2.0 **+ Commons Clause** | 1.2.2 | Private research only (fast parameter sweeps). Never inside anything we sell. |
| 6 | backtesting.py | [kernc/backtesting.py](https://github.com/kernc/backtesting.py) | **AGPL-3.0** | 0.6.6 | Private research only. Never copy its code into a product. |
| 7 | backtrader | [mementum/backtrader](https://github.com/mementum/backtrader) | **GPL-3.0** | 1.9.78.123 | Avoid. GPL and unmaintained since 2023 (deep-scan-v2). |
| 8 | nautilus_trader | [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) | LGPL-3.0 | 1.231.0 | Later, only as an unmodified library, if we ever need the same code for backtest and live. |

## 5 simple strategies for paper trading on NSE daily data

Picked for evidence and for low turnover (delivery STT is 0.1% on each side, so busy strategies lose to costs). Evidence links are in `deep-scan-v2.md`. Every one runs through our gate (`stress.py`, walk-forward, costs) before any paper run.

| # | Strategy | Rule in one line | Evidence (paper) | Link | Licence of the tool we'd use |
|---|---|---|---|---|---|
| 1 | Time-series trend | Hold a Nifty 50 index ETF while its 12-month return or 200-day average is up, else cash. | Moskowitz, Ooi & Pedersen 2012 | [doi](https://doi.org/10.1016/j.jfineco.2011.11.003) | bt (MIT) |
| 2 | Volatility targeting | Scale the position by target volatility ÷ last 20-day volatility. | Moreira & Muir 2017 | [doi](https://doi.org/10.1111/jofi.12513) | bt (MIT) |
| 3 | Cross-sectional momentum | Rank Nifty 50 stocks by 12-1 month return, hold the top slice, rebalance monthly. | Jegadeesh & Titman 1993 | [doi](https://doi.org/10.1111/j.1540-6261.1993.tb04702.x) | bt (MIT) |
| 4 | Low volatility | Hold the least volatile stocks (or the Nifty Low Volatility 50 idea), rebalance quarterly. | Frazzini & Pedersen 2014 | [doi](https://doi.org/10.1016/j.jfineco.2013.10.005) | PyPortfolioOpt (MIT) |
| 5 | Cross-asset momentum switch | Each month hold the stronger of an equity ETF and a gold ETF by 12-month return, cash if both negative. | Asness, Moskowitz & Pedersen 2013 | [doi](https://doi.org/10.1111/jofi.12021) | bt (MIT) |

Left out on purpose: pairs trading (needs overnight shorts), oscillator/candlestick rules (fail after costs), deep-learning and LLM agents (look-ahead bias). Reasons and sources: `deep-scan-v2.md`.

## Next: event-day filter (29 Oct note, reel #19)

Paper backtests should be able to skip or mark RBI policy, India CPI and US Fed decision days. `research/events.json` has only upcoming dates (two sources each). The history (2015–2026) is queued for the free agents as **K227**, with two sources per date; the filter code comes after those dates are verified.
