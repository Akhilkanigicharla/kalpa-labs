"""Sortino, volatility clustering, BH/Bonferroni in src/metrics.py (18 Dec 2026 reel checklist).

Reference numbers were produced with scipy 1.18.1 and statsmodels 0.15.0
(chi2.sf, acorr_ljungbox, multipletests) and are hard-coded so CI needs neither.
"""
import numpy as np
import pytest

from src import metrics as m


@pytest.mark.parametrize("df,x,want", [
    (1, 3.841458820694124, 0.05),
    (2, 5.991464547107979, 0.05),
    (10, 18.307038053275146, 0.05),
    (7, 2.0, 0.9598403687301016),
])
def test_chi2_sf_matches_scipy(df, x, want):
    assert m._chi2_sf(x, df) == pytest.approx(want, abs=1e-12)


def test_chi2_sf_edges():
    assert m._chi2_sf(0.0, 3) == 1.0
    with pytest.raises(ValueError):
        m._chi2_sf(1.0, 0)


def test_sortino_hand_and_quantstats_definition():
    r = [0.02, -0.01, 0.03, -0.02]
    # mean 0.005; downside dev sqrt((0.01^2 + 0.02^2) / 4) over ALL four periods
    assert m.sortino(r, periods=1) == pytest.approx(0.005 / np.sqrt(0.0005 / 4))
    rng = np.random.default_rng(1)
    x = rng.normal(0.0005, 0.01, 500)
    qs = x.mean() / np.sqrt((x[x < 0] ** 2).sum() / len(x)) * np.sqrt(252)
    assert m.sortino(x) == pytest.approx(qs)


def test_sortino_no_losses_and_target():
    assert m.sortino([0.01, 0.02, 0.03]) == 0.0  # no downside: undefined, report 0
    r = np.array([0.02, 0.01, -0.01, 0.03])
    assert m.sortino(r, target=0.01, periods=1) == pytest.approx(
        (r.mean() - 0.01) / np.sqrt((np.minimum(r - 0.01, 0) ** 2).mean()))


def test_vol_clustering_matches_statsmodels():
    s = np.array([0.5, -1.2, 3.0, -0.4, 0.1, -2.5, 2.2, 0.3, -0.1, 1.8,
                  -3.1, 0.6, 0.2, -0.7, 2.9, -1.9, 0.4, 0.0, -0.2, 1.1])
    q, p = m.vol_clustering(s, lags=3)
    assert q == pytest.approx(7.577303693970101, rel=1e-10)
    assert p == pytest.approx(0.05560510635016089, rel=1e-9)


def test_vol_clustering_finds_garch_not_noise():
    rng = np.random.default_rng(7)
    n = 3000
    e = rng.standard_normal(n)
    r = np.empty(n)
    h = 1.0
    for t in range(n):
        if t:
            h = 0.05 + 0.10 * r[t - 1] ** 2 + 0.85 * h
        r[t] = np.sqrt(h) * e[t]
    assert m.vol_clustering(r)[1] < 1e-10
    assert m.vol_clustering(rng.standard_normal(n))[1] > 0.05
    with pytest.raises(ValueError):
        m.vol_clustering([0.1, 0.2], lags=5)


def test_bh_and_bonferroni_match_statsmodels():
    p = np.array([0.010, 0.040, 0.030, 0.005, 0.200, 0.049])
    assert m.bh_adjust(p) == pytest.approx([0.03, 0.0588, 0.0588, 0.03, 0.2, 0.0588])
    assert m.bonferroni_adjust(p) == pytest.approx([0.06, 0.24, 0.18, 0.03, 1.0, 0.294])
    assert len(m.bh_adjust([])) == 0
