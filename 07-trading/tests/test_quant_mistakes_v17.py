"""A506: checks for research/quant_mistakes_v17.py (the 20-mistakes diagnostics of the v1.7 replay)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "validation"))
import quant_mistakes_v17 as QM  # noqa: E402

T = pd.Timestamp


def trades(rows):
    d = pd.DataFrame(rows, columns=["t_in", "t_out", "name", "entry", "stop", "r"])
    d["t_in"], d["t_out"] = pd.to_datetime(d.t_in), pd.to_datetime(d.t_out)
    return d.assign(lot=0.01, usd=d.r * (d.entry - d.stop).abs(), skip="")


def test_stacking_labels_add_to_loser_and_winner():
    d = trades([("2026-01-05 10:00", "2026-01-05 18:00", "Pullback M5", 100.0, 95.0, 1.0),     # buy at 100
                ("2026-01-05 11:00", "2026-01-05 12:00", "Pullback M5", 98.0, 93.0, -1.0),     # buy lower while first open
                ("2026-01-05 13:00", "2026-01-05 14:00", "Pullback M5", 103.0, 98.0, 1.0),     # buy higher while first open
                ("2026-01-05 15:00", "2026-01-05 16:00", "Pullback M5", 97.0, 102.0, 1.0),     # a sell: other side = single
                ("2026-01-06 10:00", "2026-01-06 11:00", "Williams", 100.0, 99.0, 1.0)])
    s = QM.stacking(d, ["Pullback M5"]).set_index("t_in").stacked
    assert list(s.values) == ["single", "add to loser", "add to winner", "single", "-"]


def test_after_last_uses_only_trades_closed_before_entry():
    d = trades([("2026-01-05 10:00", "2026-01-05 11:00", "A", 10, 9, -1.0),
                ("2026-01-05 10:30", "2026-01-05 13:00", "A", 10, 9, -1.0),   # enters before the first closes
                ("2026-01-05 12:00", "2026-01-05 12:30", "A", 10, 9, 1.0),    # last closed before it: a loss
                ("2026-01-05 14:00", "2026-01-05 15:00", "A", 10, 9, 1.0)])   # closed before: win 12:30, then loss 13:00
    assert list(QM.after_last(d).values) == ["first", "first", "after loss", "after loss"]   # 13:00 loss follows a win: run of 1
    d2 = trades([("2026-01-05 10:00", "2026-01-05 11:00", "A", 10, 9, -1.0), ("2026-01-05 11:30", "2026-01-05 12:00", "A", 10, 9, -1.0),
                 ("2026-01-05 13:00", "2026-01-05 14:00", "A", 10, 9, 1.0)])
    assert QM.after_last(d2).values[2] == "after 2+ losses"


def test_regimes_use_only_the_day_before():
    idx = pd.bdate_range("2020-01-01", periods=900)
    c = pd.Series(np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, 900))) * 1500, index=idx)
    full = QM.regimes(c); cut = QM.regimes(c.iloc[:700])
    pd.testing.assert_frame_equal(full.iloc[:700], cut)                  # more data changes no earlier label
    c2 = c.copy(); c2.iloc[699] *= 1.5                                    # a shock on day 699 ...
    assert QM.regimes(c2).iloc[:700].equals(QM.regimes(c).iloc[:700])    # ... is not seen on day 699 itself


def test_nights_and_triple_wednesday():
    t_in = pd.Series([T("2026-12-14 10:00"), T("2026-12-16 10:00"), T("2026-12-18 10:00"), T("2026-12-14 10:00")])   # Mon, Wed, Fri, Mon
    t_out = pd.Series([T("2026-12-14 20:00"), T("2026-12-17 10:00"), T("2026-12-21 10:00"), T("2026-12-21 10:00")])
    assert list(QM.nights(t_in, t_out)) == [0, 3, 1, 7]                 # same day; Wed night x3; Fri night once; a full week = 7


def test_tail_and_diagnose_run_on_a_small_book():
    rng = np.random.default_rng(3); rows = []
    for i, day in enumerate(pd.bdate_range("2024-01-01", periods=400)):
        r = float(rng.choice([-1.0, 1.5], p=[0.55, 0.45]))
        rows.append((day + pd.Timedelta(hours=9), day + pd.Timedelta(hours=12), ["Donchian H1", "Williams"][i % 2], 100.0, 99.0, r))
    a = trades(rows); a["usd"] = a.r * 30.0
    c = pd.Series(np.linspace(1500, 2500, 800), index=pd.bdate_range("2022-06-01", periods=800))
    res, d = QM.diagnose(a, c, ["Donchian H1"])
    assert res["trades"] == 400 and set(res["D2_after_last"]) <= {"first", "after win", "after loss", "after 2+ losses"}
    t = res["D5_tail"]
    assert t["worst_day"] == -30 and t["longest_losing_run"] >= 3 and 0 <= t["p_fall_800_in_a_year"] <= 1
    assert res["D6_costs"]["extra_cost_usd"] > 0 and res["D6_costs"]["mean_nights"] == 0
    assert abs(sum(v for v in res["D7_concentration"]["share_by_setup"].values() if v > 0) - 1) < 1e-6


def test_lower_signals_have_no_look_ahead():
    """Mistake 3: the four stacking setups' entries up to a cut do not change when later bars arrive."""
    import new_families as N
    rng = np.random.default_rng(11); n = 60 * 24 * 25
    idx = pd.date_range("2025-03-03", periods=n, freq="1min")
    c = 2000 + np.cumsum(rng.normal(0, 0.15, n)); o = np.r_[c[0], c[:-1]]
    m = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.1, low=np.minimum(o, c) - 0.1, close=c), index=idx)
    for tf in ("1h", "30min"):
        full, cut = N.donchian(m, tf), N.donchian(m.iloc[: n * 2 // 3], tf)
        last = n * 2 // 3 - 1
        a = full[full.ei < last][["ei", "side", "stop_dist"]].reset_index(drop=True)
        b = cut[cut.ei < last][["ei", "side", "stop_dist"]].reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b)


def test_v17_v18_lower_signals_with_trend_have_no_look_ahead():
    """Mistake 3 (22 Dec re-check for v1.8): all four stacking setups as the replay builds them, H4 trend filter
    included (pullbacks M15/M5 had no such test), give the same entries up to a cut when later bars arrive, and the
    same exits for trades that closed before the cut. Many cuts, so a look-ahead of even one H4 bar shows up where
    the trend turns near a cut."""
    import stack_hours_v17 as SH
    rng = np.random.default_rng(23); n = 60 * 24 * 40
    idx = pd.date_range("2025-03-03", periods=n, freq="1min")
    c = 2000 + np.cumsum(rng.normal(0, 0.15, n)); o = np.r_[c[0], c[:-1]]
    m = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.1, low=np.minimum(o, c) - 0.1, close=c), index=idx)
    full = SH.lower_signals(m)
    assert set(full) == {"Donchian H1", "Donchian M30", "Pullback M15", "Pullback M5"}
    for cut in np.linspace(n // 3, n - 60, 40).astype(int) + rng.integers(0, 240, 40):
        part, last = SH.lower_signals(m.iloc[:cut]), cut - 1
        for name in full:
            a = full[name][full[name].ei < last].reset_index(drop=True)
            b = part[name][part[name].ei < last].reset_index(drop=True)
            assert len(a) > 0, name
            pd.testing.assert_frame_equal(a[["ei", "side", "stop_dist"]], b[["ei", "side", "stop_dist"]], obj=f"{name} cut {cut}")
            done = (a.xi < last).values
            assert list(a.xi[done]) == list(b.xi[done]), f"{name} cut {cut}"

def test_per_10k_scales_by_the_balance_at_entry():
    d = trades([("2026-01-05 10:00", "2026-01-05 11:00", "A", 10, 9, 1.0), ("2026-01-05 12:00", "2026-01-05 13:00", "A", 10, 9, 1.0)])
    d["usd"] = [10_000.0, 400.0]                                         # the first trade doubles the balance
    assert list(QM.per_10k(d).round(6)) == [10_000.0, 200.0]
