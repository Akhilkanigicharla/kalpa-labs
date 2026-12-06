"""A435: the multi-firm simulator equals the E8 one on E8 rules, and each other firm's rule works as written."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import e8_funded as EF  # noqa: E402
import prop_firms as P  # noqa: E402

D0 = 1_600_000_000 // 86400 * 86400


def _days(spec, dist=11.0):
    t_in = np.array([D0 + d * 86400 + 3600 for d, _ in spec]); u = np.array([x for _, x in spec], float)
    return t_in, t_in + 600, np.full(len(spec), dist), u, u.copy()


def test_e8_rules_match_the_e8_simulator_on_random_trades():
    rng = np.random.default_rng(3)
    for seed in range(3):
        n = 700; t_in = D0 + np.sort(rng.integers(0, 1300 * 86400, n)); t_out = t_in + rng.integers(600, 4 * 86400, n); d = rng.uniform(3, 40, n)
        u = rng.choice([2.0, -1.0, 5.0], n, p=[0.4, 0.55, 0.05]) * (d + 0.2)
        for start in (D0, D0 + 200 * 86400):
            for risk in (0.30, 0.50):
                a = EF.simulate(t_in, t_out, d, u, start, 10_000.0, risk, None, False, 0.01, open_cap_pct=2.0, usd_001_one=u)
                b = P.simulate(t_in, t_out, d, u, u, start, P.FIRMS["E8 Pro"], risk)
                assert (a["challenge"], a["funded"], a["payouts"], a["paid"], a["first_pay_days"]) == (b["challenge"], b["funded"], b["payouts"], b["paid"], b["first_pay_days"])


def test_ftmo_two_phases_minimum_days_and_day_14_reward():
    f = P.FIRMS["FTMO 2-Step"]                                   # 4 lots x 70 = +280 a day; 10% = 4 days, then 5% = 2 days but 4 trading days needed
    spec = [(d, 70.0) for d in range(4)] + [(d, 70.0) for d in range(5, 9)] + [(d, 10.0) for d in range(10, 30)]
    r = P.simulate(*_days(spec), D0, f, 0.50)
    assert r["challenge"] == "pass" and r["phases_passed"] == 2 and r["payouts"] >= 1
    assert r["first_pay_days"] >= 10 + 14                         # first funded trade on day 10, reward from day 14 after it


def test_hyper_growth_pause_keeps_the_account_and_stops_the_day():
    f = P.FIRMS["The5ers Hyper Growth"]; t_in = np.array([D0 + 3600, D0 + 7200, D0 + 10800]); t_out = t_in + 600
    d = np.full(3, 11.0); u = np.array([-90.0, 50.0, 50.0])            # -360 = 3.6% -> pause; the next two trades of that day are not taken
    r = P.simulate(t_in, t_out, d, u, u, D0, f, 0.50, horizon_days=5)
    assert r["challenge"] == "open" and r["payouts"] == 0
    tight = dict(f, day_mode="terminate"); assert P.simulate(t_in, t_out, d, u, u, D0, tight, 0.50, horizon_days=5)["challenge"] == "fail"


def test_ftmo_one_step_best_day_and_trailing_floor():
    f = P.FIRMS["FTMO 1-Step"]
    big = [(0, 260.0)] + [(d, 1.0) for d in range(1, 6)]               # +1,040 on day 0: target met but one day is all the profit -> no pass yet
    assert P.simulate(*_days(big), D0, f, 0.50, horizon_days=10)["challenge"] == "open"
    spread = [(d, 70.0) for d in range(4)]                             # four equal days: best day 25% -> pass
    assert P.simulate(*_days(spread), D0, f, 0.50, horizon_days=10)["challenge"] == "pass"
    trail = [(0, 60.0), (1, 60.0), (2, -70.0), (3, -70.0)]             # peak 10,480 -> floor 9,480; days of -280 (2.8%, under the 3% day rule) -> 9,920 survives
    assert P.simulate(*_days(trail), D0, f, 0.50, horizon_days=10)["challenge"] == "open"
    worse = trail + [(4, -70.0), (5, -70.0)]                           # 9,360 < 9,480 -> fail (a static 10% floor at 9,000 would still be fine)
    assert P.simulate(*_days(worse), D0, f, 0.50, horizon_days=10)["challenge"] == "fail"
    assert P.simulate(*_days(worse), D0, dict(f, max_mode="static", best_day=None), 0.50, horizon_days=10)["challenge"] == "open"


def test_high_stakes_needs_three_profitable_days():
    f = P.FIRMS["The5ers High Stakes"]
    two = [(0, 110.0), (1, 110.0)]                                     # +880 in two days: 8.8% but only 2 profitable days
    assert P.simulate(*_days(two), D0, f, 0.50, horizon_days=10)["challenge"] == "open"
    three = two + [(2, 13.0)]                                          # +52 = 0.52% on a third day -> pass
    assert P.simulate(*_days(three), D0, f, 0.50, horizon_days=10)["phases_passed"] == 1
