"""A641: the trade simulator, the hedge and the reel's basket, checked by hand on tiny price paths."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "research")]
pytest.importorskip("lightgbm")
H = pytest.importorskip("hedge90"); INF = np.array([np.inf])


def path(*c):
    c = np.array(c, float); o = np.r_[c[0], c[:-1]]; return o, np.maximum(o, c), np.minimum(o, c), np.zeros(len(c))


def one(p, side, risk, goal=INF, trig=INF, lock=INF, back=INF):
    r, e, b, k, s = H.go(*p, np.array([0]), np.array([side]), np.array([float(risk)]), goal, trig, lock, back, 0.2); return round(float(r[0]), 6), int(e[0]), int(k[0])


def test_goal_and_stop():
    assert one(path(100, 101, 102, 103), 1, 4, goal=np.array([2.0])) == (0.5, 3, 0)          # in at 100.2, goal 102.2
    assert one(path(100, 99, 97, 95), 1, 4, goal=np.array([2.0])) == (-1.0, 3, 1)            # stop 96.2
    assert one(path(100, 101, 103, 105), -1, 4, goal=np.array([2.0])) == (-1.0, 3, 1)        # a sell is closed at the ask: stop 104


def test_lock_never_gives_the_win_back():
    r, e, k = one(path(100, 102, 104, 101, 95), 1, 4, trig=np.array([1.4]), lock=np.array([1.0]), back=np.array([2.0])); assert k == 2 and r == pytest.approx((102.0 - 100.2) / 4)     # best 104, 2 behind it


def test_reel_basket_wins_on_a_pullback_and_dies_in_a_trend():
    n = np.zeros(400); a = lambda p, start: H.reel(p[0], p[1], p[2], n[:len(p[0])], 0, len(p[0]), start, 0, .02, .08, 3.0, 8.0, 14.0, 0.0, 0.0, 0.0, 0.0, 0.0, 100)  # noqa: E731
    back = path(3630, 3632, 3634, 3636, 3638.5, 3637, 3635, 3634, 3634); cash, twin, rounds, wins, worst, dead, r = a(back, 1e4)
    assert (rounds, wins, dead) == (1, 1, -1) and r[0] == pytest.approx(20.0) and twin == pytest.approx(cash)          # reel's own numbers: +6 and +14; the plain trade ends with the same money
    up = path(*np.arange(3630, 3760, 1.0)); cash, twin, rounds, wins, worst, dead, r = a(up, 1e3); assert cash == 0 and dead > 0 and rounds == 0


def test_two_equal_legs_cancel():
    p = path(100, 101, 103, 102, 104); o = p[0]; buy = o[4] - (o[0] + .2); sell = o[0] - (o[4] + .2); assert buy + sell == pytest.approx(-0.4)


def test_one_formula_walk():
    O = pytest.importorskip("one_formula"); p = path(100, 102, 104, 101, 95); z = np.zeros(5, bool); a = lambda v, x=-1, g=np.inf: O.walk(*p, np.array([0]), np.array([x]), np.array([1]), np.array([4.0]), np.array([g]), v, .2, z, True)  # noqa: E731
    assert a(O.PLAIN)[1][0] == pytest.approx(-1.0)                                     # no steps: back to the first stop at 96.2
    assert a(O.STEPS)[1][0] == pytest.approx(0.5 / 4)                                    # best +0.95R: the stop had moved to the entry plus costs
    assert a(O.PLAIN, 3)[1][0] == pytest.approx((104 - 100.2) / 4)                     # closed by time at the open of minute 3
    assert a(O.PLAIN, -1, .5)[1][0] == pytest.approx(.5)
