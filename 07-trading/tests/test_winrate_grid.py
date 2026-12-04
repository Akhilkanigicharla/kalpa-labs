"""A380: win-rate grid: the pass rule and the scale-out simulator behave as pre-registered."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import winrate_grid as W  # noqa: E402

GOOD = dict(trades=400, win=0.61, r=0.08, r_h1=0.06, r_h2=0.10, r_2x=0.02)


def test_a_high_win_rate_alone_never_passes():
    assert W.base_ok(GOOD, 0.60)
    assert not W.base_ok({**GOOD, "win": 0.59}, 0.60) and W.base_ok({**GOOD, "win": 0.45}, 0.44)
    assert not W.base_ok(dict(trades=900, win=0.64, r=-0.07, r_h1=-0.09, r_h2=-0.04, r_2x=-0.09), 0.60)   # 12h 0.5R in the report
    assert not W.base_ok({**GOOD, "trades": 299}, 0.60) and not W.base_ok({**GOOD, "r_h1": 0.043}, 0.60)


def test_neighbouring_targets_must_also_be_positive():
    row = {str(t): dict(r=v) for t, v in zip(W.TARGETS, (0.12, 0.06, 0.01, -0.03, -0.07))}
    assert W.neighbours_ok(row, 1.5) and W.neighbours_ok(row, 2.0)
    assert not W.neighbours_ok(row, 1.0) and not W.neighbours_ok(row, 0.5)
    assert len(W.TFS) * 2 * len(W.TARGETS) == 100


def _run(h, lo, c, o, f=0.5):
    a = lambda x: np.array(x, dtype=float)
    return W.make_scale_sim(f)(a(h), a(lo), a(c), a(o), np.array([0]), a([100.0]), a([90.0]), 5, 10, 2.0)


def test_scale_out_half_at_first_target_then_stop_at_entry():
    #        bar0  fill  T1 hit  back to entry
    eb, xb, en, st, xp = _run(h=[102, 102, 106, 104, 104], lo=[101, 99, 101, 99, 99], c=[101, 101, 104, 100, 100], o=[101, 101, 101, 103, 100])
    assert (eb[0], xb[0], en[0]) == (1, 3, 100.0) and xp[0] == 102.5          # half at 105, half at 100


def test_scale_out_runner_reaches_2r_and_full_stop_before_first_target():
    _, _, _, _, xp = _run(h=[102, 102, 106, 121, 121], lo=[101, 99, 101, 104, 110], c=[101, 101, 104, 118, 118], o=[101, 101, 101, 104, 118])
    assert xp[0] == 112.5                                                     # half at 105, half at 120
    _, xb, _, _, xp = _run(h=[102, 102, 103, 103, 103], lo=[101, 99, 89, 95, 95], c=[101, 101, 92, 96, 96], o=[101, 101, 100, 96, 96])
    assert xp[0] == 90.0 and xb[0] == 2                                       # both halves stopped: a full 1R loss
