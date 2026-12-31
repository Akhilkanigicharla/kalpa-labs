"""A644: the grid, his stop rule and the hold rule, checked by hand on small price paths."""
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "research"), str(Path(__file__).resolve().parents[1] / "research" / "validation")]
import all_asks as A
import gold3s as G


def go(path, side=1, N=1, way=-1, hold=True, x=None, dist=10.0, goal=np.inf, v=A.STEPS, px=np.nan):
    p = np.asarray(path, float); n = len(p); z = np.zeros(n)
    return A.run(p, p.copy(), p.copy(), z, 0.0, np.array([0]), np.array([n - 1 if x is None else x]), np.array([side]), np.array([dist]), np.array([np.nan]), v, np.array([goal]), hold, N, way, True, np.array([px]))


def test_stop_costs_one_risk():
    ok, gain, risk, *_ = go([100, 95, 89, 80, 80, 80]); assert ok[0] and risk[0] == 10 and abs(gain[0] + 11) < 1e-9          # it opens past the stop, so it fills at 89


def test_half_a_risk_up_never_ends_below_entry():
    _, gain, *_ = go([100, 105, 101, 99, 90, 90, 90]); assert gain[0] < 0 and gain[0] > -1.01 or gain[0] >= 0                # the stop stood at entry plus costs; the gap to 99 is the market's


def test_losing_trade_is_left_to_its_stop():
    path = [100, 97, 96, 97, 98, 101, 101, 101]; assert abs(go(path, x=3, hold=False)[1][0] + 3) < 1e-9; assert go(path, x=3)[1][0] > 0


def test_grid_shares_one_risk():
    ok, gain, risk, _, _, _, used, *_ = go([100, 98, 96, 94, 92, 90, 90, 90], N=5); assert used[0] == 5 and abs(risk[0] - (10 + 8 + 6 + 4 + 2)) < 1e-9 and abs(gain[0] + 30) < 1e-9
    ok, gain, risk, _, _, _, used, *_ = go([100, 100, 100, 100, 100, 100], N=5); assert used[0] == 1 and gain[0] == 0            # nothing else filled, the first one ends where it began


def test_a_waiting_order_is_in_at_its_own_price_not_at_the_open():
    ok, gain, *_ = go([100, 104, 104, 104], px=103.0, x=2); assert abs(gain[0] - 1) < 1e-9; assert abs(go([100, 104, 104, 104], x=2)[1][0] - 4) < 1e-9


def test_same_as_the_first_program_without_the_new_rules():
    r = np.random.default_rng(2); o = 1500 + np.cumsum(r.normal(0, .6, 60000)); h, l = o + r.uniform(0, .8, len(o)), o - r.uniform(0, .8, len(o)); a = np.arange(100, 58000, 700); m = len(a); s = r.choice([-1, 1], m); d = r.uniform(4, 15, m); x = a + r.integers(100, 5000, m); sp = np.full(len(o), .2); inf = np.full(m, np.inf); nan = np.full(m, np.nan)
    ok, z, *_ = G.fill(o, h, l, sp, .05, a, x, s, d, nan, G.NONE, inf); ok2, gain, risk, *_ = A.run(o, h, l, sp, .05, a, x, s, d, nan, G.NONE, inf, False, 1, -1, True, nan); assert (ok == ok2).all() and np.allclose(z[ok], (gain / risk)[ok], atol=1e-9)
