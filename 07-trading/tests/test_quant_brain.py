"""A381: quant brain: labels match the EA-order fills, sessions and the pass rule are as pre-registered."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import ea_order as EO  # noqa: E402
import quant_brain as B  # noqa: E402


def test_sessions_cover_the_day():
    s = B.session(np.arange(24))
    assert list(s[[0, 6, 22, 23]]) == [0, 0, 0, 0] and list(s[[7, 12]]) == [1, 1] and list(s[[13, 21]]) == [2, 2]


def test_a_zone_alone_fills_and_exits_like_the_ea_order_simulator():
    rng = np.random.default_rng(1); n = 400
    c = 100 + np.cumsum(rng.normal(0, 1, n)); o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n); lo = np.minimum(o, c) - rng.random(n)
    for k in (20, 150, 300):
        zk = np.array([k]); top = np.array([c[k] - 0.5]); stop = np.array([c[k] - 2.5])
        ok, xb, en, xp = B._alone(h, lo, c, o, zk, top, stop, 20, 48, 2.0)
        eb, xb2, en2, st2, xp2 = EO._sim_ea(h, lo, c, o, zk, top, stop, 20, 48, 2.0)
        assert bool(ok[0]) == (len(eb) == 1)
        if ok[0]:
            assert (xb[0], en[0], xp[0]) == (xb2[0], en2[0], xp2[0])


def test_pass_needs_profit_in_both_halves_and_a_lift_over_no_brain():
    base = dict(r_h1=0.02, r_h2=0.03)
    good = dict(trades=400, r_h1=0.06, r_h2=0.07, r_2x=0.01)
    assert B.passes(good, base)
    assert not B.passes({**good, "r_h1": -0.15}, base) and not B.passes({**good, "trades": 250}, base)
    assert not B.passes(good, dict(r_h1=0.08, r_h2=0.03))                     # no lift in the first half
    assert B.PICKS == {"B30": 0.70, "B10": 0.90} and len(B.TFS) * len(B.SETUPS) * len(B.SIDES) == 36
