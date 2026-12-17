"""Reference-value checks for the Sharpe statistics in src/metrics.py (reel 18 Dec 2026).

The reel's repo (DipperPol/quant-formulas-trading, MIT) makes the point that an agent should
call a tested formula, not guess it. Our PSR / DSR decide whether a bot change may go live, but
test_lab.py only checks their direction. These tests pin them to numbers from outside our code:

- expected_max_sharpe: Bailey & Lopez de Prado, "The False Strategy Theorem", Amer. Math.
  Monthly 128(9), 2021, section 5: with true Sharpe 0, unit variance and K = 1000 trials the
  expected maximum Sharpe is 3.26.
- Normal quantiles and CDF from Python's own statistics.NormalDist (an independent code path).
- PSR worked by hand from the 2012 paper's formula with moments computed here, not by metrics.
Synthetic data only; no network.
"""
from math import e, sqrt
from statistics import NormalDist

import numpy as np
import pytest

from src import metrics

N01 = NormalDist()
EULER_GAMMA = 0.5772156649015329


def _emax_reference(variance: float, n: int) -> float:
    g = EULER_GAMMA
    return sqrt(variance) * ((1 - g) * N01.inv_cdf(1 - 1 / n) + g * N01.inv_cdf(1 - 1 / (n * e)))


def _psr_reference(r: np.ndarray, benchmark: float) -> float:
    n = len(r)
    sr = r.mean() / r.std(ddof=1)
    z = (r - r.mean()) / r.std(ddof=0)
    g3, g4 = (z ** 3).mean(), (z ** 4).mean()  # kurtosis not excess: normal = 3
    return N01.cdf((sr - benchmark) * sqrt(n - 1) / sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))


def test_expected_max_sharpe_matches_false_strategy_theorem_paper():
    assert metrics.expected_max_sharpe(1.0, 1000) == pytest.approx(3.26, abs=0.01)


@pytest.mark.parametrize("n", [2, 10, 100, 1000, 100_000])
@pytest.mark.parametrize("variance", [1.0, 0.5, 1 / 1249])
def test_expected_max_sharpe_matches_stdlib_normal(n, variance):
    assert metrics.expected_max_sharpe(variance, n) == pytest.approx(_emax_reference(variance, n), rel=1e-8)


def test_expected_max_sharpe_one_trial_is_zero():
    assert metrics.expected_max_sharpe(1.0, 1) == 0.0


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("benchmark", [0.0, 0.02, 0.05])
def test_psr_matches_hand_formula_on_skewed_fat_tailed_returns(seed, benchmark):
    rng = np.random.default_rng(seed)
    # Skewed, fat-tailed daily returns, like a stop-and-target bot: many small wins, rare big losses.
    r = np.where(rng.random(1250) < 0.97, rng.normal(0.003, 0.004, 1250), rng.normal(-0.03, 0.02, 1250))
    assert metrics.psr(r, benchmark) == pytest.approx(_psr_reference(r, benchmark), abs=1e-9)


def test_dsr_equals_psr_against_expected_max_sharpe():
    rng = np.random.default_rng(7)
    r = rng.normal(0.0008, 0.01, 1250)
    v, n = 0.5 / 252, 100  # variance of per-day Sharpe across 100 trials
    assert metrics.dsr(r, n, v) == pytest.approx(_psr_reference(r, _emax_reference(v, n)), abs=1e-9)


def test_dsr_default_variance_is_one_over_n_minus_1():
    rng = np.random.default_rng(3)
    r = rng.normal(0.0005, 0.01, 500)
    assert metrics.dsr(r, 50) == pytest.approx(metrics.dsr(r, 50, 1 / 499), abs=1e-12)

