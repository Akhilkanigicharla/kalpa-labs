# Reel check 18 Dec 2026 (second Facebook reel): "14 quant terms" checklist (A498, T0049)

Asked by Akhil 18 Dec 2026 (shared https://www.facebook.com/share/r/18gqFSyc5B/). Research only; the bot is unchanged.

## What the reel is

Opened logged out in the cloud browser (facebook.com/reel/1195663823172978, creator Kishan Chawla, public, about 233 likes and 40 shares on 18 Dec). It is a 20-second talking-head clip, not an ad and not a tool: "If you know Monte Carlo simulation, walk-forward optimization, Sharpe ratio, Sortino ratio, Kelly criterion, bootstrapping, regime detection, statistical arbitrage, hypothesis testing, out-of-sample validation, volatility clustering and multiple testing bias ... congratulations, you know what actual trading is." Each term has a card with an Investopedia logo; I could not confirm the cards came from Investopedia. No repo, app or link is shown in the frames. The caption and comments need a Facebook log-in, so they were not read.

## The 14 terms against what the lab already has

| Term (reel card) | Already in Kalpa? | Where |
|---|---|---|
| Monte Carlo simulation | Yes | `src/smc.py` ruin by Monte Carlo reshuffles |
| Walk-forward optimization | Yes | `src/gate.py` `walk_forward` (gate step) |
| Sharpe ratio | Yes, plus PSR/DSR | `src/metrics.py`; PR 95 pins it to outside numbers |
| Sortino ratio | **Added now** | `src/metrics.py` `sortino` (was only inside quantstats tear-sheets) |
| Kelly criterion | Yes (checked, not used for sizing) | `research/book_ideas.py`; PR 95 note |
| Bootstrapping | Yes | `src/msnr.py` 2,000 bootstrap resamples |
| Market regime detection | Yes | `src/strategies.py` `regime_filter`, `markov_regime` |
| Statistical arbitrage (cointegrated pairs) | No, skipped | The gold bot trades one symbol (XAUUSD); pairs need a second leg. Not for now. |
| Hypothesis testing | Yes | t-stat gate in `src/intraday.py`; PSR in the gate |
| Out-of-sample validation | Yes | gate OOS, PBO (CSCV) |
| Volatility clustering | **Added now** | `src/metrics.py` `vol_clustering` (McLeod-Li test) |
| Multiple testing bias (Bonferroni, Benjamini-Hochberg) | DSR + PBO yes; **BH/Bonferroni added now** | `src/metrics.py` `bh_adjust`, `bonferroni_adjust` |

## What was built

- `src/metrics.py`: `sortino`, `vol_clustering` (with an exact chi-square tail, no scipy needed in src), `bh_adjust`, `bonferroni_adjust`.
- `tests/test_metrics_reel_checklist.py`: 10 tests. Reference numbers from scipy 1.18.1 and statsmodels 0.15.0 are hard-coded, so CI needs neither.
- `research/multiple_testing_scan.py` (T0049, logged in `trials.csv` before running): every (trade list, setup) in `research/validation` with at least 30 trades; the same trade series saved in several files counts once.

## Triple check of the three formulas

1. Papers / standards: Sortino downside deviation divides by ALL observations (CFA Institute GIPS article "The Sortino Ratio", which calls dividing by the losing count "a fairly common mistake"); McLeod & Li (1983) = Ljung-Box Q on squared residuals (MathWorks "Detect ARCH effects" uses the same Ljung-Box-on-squares check); Benjamini & Hochberg (1995) step-up.
2. Libraries: chi-square tail matches scipy to 3e-15 for df 1-30; Q and p match statsmodels `acorr_ljungbox` exactly on a GARCH(1,1) and an iid series; BH matches `scipy.stats.false_discovery_control` and statsmodels `fdr_bh` to 3e-17; Bonferroni matches statsmodels exactly; Sortino equals the quantstats formula.
3. Hand: a 4-trade Sortino worked by hand; a simulated GARCH series is flagged (p < 1e-10) and white noise is not (p = 0.57).

## Result: which gold setups survive 80 tries (T0049)

80 distinct trade series. Raw p <= 0.05: 31. After Benjamini-Hochberg (q <= 0.05): 16. After Bonferroni: 1 (Williams).

Setups in the running bot (v1.5):

| Setup | Trade list | Trades | Mean R | Win | p (one-sided) | BH q | Bonferroni | Sortino per trade |
|---|---|---|---|---|---|---|---|---|
| Williams | world-cup-williams-trades-2009-2026.csv | 2264 | +0.099 | 51.3% | 0.0004 | 0.029 | 0.029 | 0.140 |
| Donchian H4 | release-v1.0.1-trades.csv | 316 | +0.326 | 37.7% | 0.0052 | 0.043 | 0.413 | 0.461 |
| Order block (strong) | ob-strength-strong-trades-2009-2026.csv | 277 | +0.211 | 42.6% | 0.0070 | 0.043 | 0.557 | 0.280 |
| 12h buy | release-v1.0.1-trades.csv | 598 | +0.138 | 39.5% | 0.0094 | 0.047 | 0.750 | 0.178 |
| News drift | release-v1.0.1-trades.csv | 326 | +0.144 | 42.0% | 0.0619 | 0.142 | 1.000 | 0.200 |
| News drift (brain v5 list) | brain-v5-news-drift-trades-2009-2026.csv | 334 | +0.129 | 41.3% | 0.0809 | 0.166 | 1.000 | 0.177 |
| Volume profile (TPO) | volume-profile-tpo-trades-2009-2026.csv | 1351 | +0.039 | 43.8% | 0.0943 | 0.189 | 1.000 | 0.059 |

Reading: Williams, Donchian H4, strong order blocks and 12h buy stay real after the correction. News drift and volume profile (TPO) do not: on these lists their edge cannot yet be told apart from luck across 80 tries. EMT M5 has no saved trade list, so it was not tested. This screen treats trades as independent and uses R as recorded in each file; it does not replace the gate (PSR/DSR/PBO, walk-forward, cost stress). The v1.5 brain already blocks News drift on most entries.

Suggested use (needs Akhil's yes before any bot change): watch News drift and volume profile in the demo-week review; add `bh_q` as a column when new setups are tried.

Side check: on the only price series saved in the repo (Nifty 15-minute, 23 Sep-27 Nov 2026, 1,099 bars) the clustering test found none (p = 0.98), but two months is too short to say anything. Gold prices live only in the Actions cache, so the gold run waits for a backtest job.

## Sources

- Reel: https://www.facebook.com/reel/1195663823172978 (watched 18 Dec 2026, logged out)
- CFA Institute, "The Sortino Ratio": https://rpc.cfainstitute.org/-/media/documents/code/gips/the-sortino-ratio.pdf
- MathWorks, Detect ARCH effects: https://www.mathworks.com/help/econ/detect-arch-effects.html
- SciPy false_discovery_control: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html
- Benjamini & Hochberg (1995), JRSS B 57(1); McLeod & Li (1983), J. Time Series Analysis 4(4); Sortino & Price (1994), Journal of Investing 3(3).
