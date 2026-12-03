"""A360: no-look-ahead tests for the Drive-folder ideas (research/drive_ideas.py).
Truncation test: computing on data cut at bar t gives the same decision for every bar <= t."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research"))
import drive_ideas as DI  # noqa: E402
from src.smc import Zone, simulate  # noqa: E402


def _h1(n=1500, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-06", periods=n, freq="h")
    c = 2000 + np.cumsum(rng.normal(0, 3, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.5, n)
    hi = np.maximum(o, c) + rng.exponential(2, n)
    lo = np.minimum(o, c) - rng.exponential(2, n)
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx)


def _h4(h1):
    return h1.resample("4h", label="left", closed="left").agg(
        dict(open="first", high="max", low="min", close="last")).dropna()


def _zones(d, step=25):
    c, lo = d.close.values, d.low.values
    return [Zone(i, c[i] - 1.0, c[i] - 3.0, lo[i] - 4.0, "t") for i in range(20, len(d) - 5, step)]


def test_trail_off_matches_reference_simulator():
    d = _h1()
    z = _zones(d)
    a = simulate(d, z, wait=10, hold=24, rr=2.0, cost=0.0002)
    b = DI.simulate_trail(d, z, wait=10, hold=24, rr=2.0, cost=0.0002, trail=None)
    assert len(a) == len(b) > 10
    assert np.allclose(a.r.values, b.r.values) and (a.exit_bar.values == b.exit_bar.values).all()


def test_trail_changes_some_exits_and_never_peeks():
    d = _h1()
    z = _zones(d, 15)
    tr = dict(DI.TRAIL_DEFAULT, rng_atr=0.5, body=0.5, prog=0.5)     # loose, so the trail fires in a small sample
    full = DI.simulate_trail(d, z, wait=10, hold=24, rr=2.0, cost=0.0, trail=tr)
    assert (full.reason == "trail").any()
    for cut in (400, 777, 1200):
        part = DI.simulate_trail(d.iloc[:cut + 1], [q for q in z if q.known_at < cut], wait=10, hold=24, rr=2.0,
                                 cost=0.0, trail=tr)
        f = full[full.exit_bar < cut].set_index("known_at")
        p = part[part.exit_bar < cut].set_index("known_at")
        common = f.index.intersection(p.index)
        assert len(common) == len(f)
        assert np.allclose(f.loc[common, "r"], p.loc[common, "r"])


def test_marubozu_rule_definition():
    o, h, lo, c = (np.array([v]) for v in (100.0, 110.2, 99.8, 110.0))
    a = np.array([10.0])
    assert DI.marubozu(o, h, lo, c, a, 0, entry=100.0, target=112.0, body=0.8, rng_atr=1.0, prog=0.8)
    assert not DI.marubozu(o, h, lo, c, a, 0, entry=100.0, target=140.0, body=0.8, rng_atr=1.0, prog=0.8)  # far from TP
    assert not DI.marubozu(c, h, lo, o, a, 0, entry=100.0, target=112.0, body=0.8, rng_atr=1.0, prog=0.8)  # red bar
    assert not DI.marubozu(o, h, lo, c, a * 2, 0, entry=100.0, target=112.0, body=0.8, rng_atr=1.0, prog=0.8)  # small


def test_h4_regime_truncation():
    h4 = _h4(_h1(4000))
    full = DI.h4_regime(h4)
    assert (full.score >= 3).any()
    for j in (230, 400, len(h4) - 2):
        part = DI.h4_regime(h4.iloc[:j + 1])
        assert part.iloc[-1].tolist() == full.iloc[j].tolist()
        assert part.equals(full.iloc[:j + 1])


def test_regime_join_uses_only_closed_h4_bars():
    idx = pd.date_range("2025-01-06", periods=3, freq="4h")
    reg = pd.DataFrame(dict(score=[1, 5, 6], dir=[1, -1, 1]), index=idx + pd.Timedelta("4h"))
    g = DI.regime_at([idx[1] + pd.Timedelta("3h"), idx[1] + pd.Timedelta("4h"), idx[0]], reg)
    assert g.score.tolist() == [1, 5, 0]          # mid-bar sees the previous close; before any close -> 0


def test_regime_gate_keeps_4h_and_filters_by_side():
    h1 = _h1(4000); h4 = _h4(h1)
    reg = DI.h4_regime(h4)
    t_in = reg.index[300:330]
    t = pd.DataFrame(dict(t_in=list(t_in) * 2, t_out=list(t_in) * 2, side=[1] * 30 + [-1] * 30, r=0.0,
                          strategy=["MSNR fresh_v long 1h"] * 30 + ["MSNR fresh_v long 4h"] * 30))
    out = DI.regime_gate(t, h4)
    assert (out.strategy.str.endswith("4h")).sum() == 30
    g = DI.regime_at(out[out.strategy.str.endswith("1h")].t_in, reg)
    assert ((g.score >= 3) & (g.dir == 1)).all()


def test_sweep_signals_truncation_and_entry_next_bar():
    h1 = _h1(3000); h4 = _h4(h1)
    full = DI.sweep_signals(h1, h4)
    assert len(full) > 5
    for cut in (1200, 2000, 2900):
        close_cut = h1.index[cut] + pd.Timedelta("1h")
        h4c = h4[h4.index + pd.Timedelta("4h") <= close_cut]
        part = DI.sweep_signals(h1.iloc[:cut + 1], h4c)
        assert [s for s in full if s[0] <= cut] == part
    tr = DI.sweep_trades(h1, h4)
    t_sig = {h1.index[s[0] + 1] for s in full if s[0] + 1 < len(h1)}
    assert set(tr.t_in) <= t_sig and (tr.dist > 0).all()
