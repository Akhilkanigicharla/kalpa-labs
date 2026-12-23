"""A545: the top-down inputs use only closed bars (no lookahead) and match their written definitions."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import topdown_features as TF  # noqa: E402


def minutes(days=45, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=days * 1440, freq="1min")
    idx = idx[idx.dayofweek < 5]
    c = 2000 + np.cumsum(rng.normal(0, 0.4, len(idx))) + 15 * np.sin(np.arange(len(idx)) / 3000)
    o = np.r_[c[0], c[:-1]]; sp = np.abs(rng.normal(0, 0.25, len(idx)))
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + sp, low=np.minimum(o, c) - sp, close=c), index=idx)


def trades(m, n=40, seed=1):
    rng = np.random.default_rng(seed)
    ti = pd.DatetimeIndex(np.sort(rng.choice(m.index[m.index >= m.index[0] + pd.Timedelta("12D")], n, replace=False)))
    side = rng.choice([1, -1], n)
    return pd.DataFrame(dict(t_in=ti, side=side, entry=m.open.reindex(ti).values))


def test_no_lookahead_cut_at_entry():
    m = minutes(); t = trades(m); full = TF.topdown_features(m, t)
    for i in range(0, len(t), 4):
        cut = m[m.index < t.t_in.iloc[i]]
        one = TF.topdown_features(cut, t.iloc[[i]])
        for col in TF.TD:
            a, b = full[col].iloc[i], one[col].iloc[0]
            assert (a == b) or (np.isnan(a) and np.isnan(b)) or abs(a - b) < 1e-9, (i, col, a, b)


def test_values_in_range_and_side_symmetry():
    m = minutes(seed=3); t = trades(m, 60, seed=4); f = TF.topdown_features(m, t)
    assert set(np.unique(f.td_h4_bos)) <= {-1.0, 0.0, 1.0}
    assert f.td_score.between(0, 4).all()
    assert (f.td_liq_room.dropna() >= 0).all() and (f.td_liq_room.dropna() <= TF.CAP).all()
    assert f.td_m15_pos.dropna().between(0, 1).all()
    flip = TF.topdown_features(m, t.assign(side=-t.side))
    assert np.allclose(flip.td_h4_bos, -f.td_h4_bos)
    ok = f.td_liq_room.notna()
    assert np.allclose(flip.td_liq_room[ok], f.td_liq_risk[ok]) and np.allclose(flip.td_liq_risk[ok], f.td_liq_room[ok])


def test_swings_and_break_of_structure():
    h = np.array([1, 2, 5, 3, 2, 3, 4, 8, 6, 5, 9, 7, 6], float); lo = h - 1
    sh, sl = TF.swings(h, lo)
    assert list(np.flatnonzero(sh)) == [2, 7, 10]
    lc = TF.last_confirmed(h, sh)
    assert np.isnan(lc[3]) and lc[4] == 5 and lc[8] == 5 and lc[9] == 8   # swing at 7 known at bar 9
    b = pd.DataFrame(dict(open=h, high=h, low=lo, close=h - 0.5))
    st = TF.bos_state(b)
    assert st[6] == 0 and st[7] == 1                                  # bar 7 closes 7.5 above swing high 5 (known at bar 4)


def test_next_beyond():
    v = np.array([3, 1, 2, 5, 4], float)
    assert list(TF.next_beyond(v, True)) == [3, 2, 3, 5, 5]
    assert list(TF.next_beyond(v, False)) == [1, 5, 5, 4, 5]
