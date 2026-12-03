"""Drive bots standalone backtest: no look-ahead (truncation test per bot) and engine rules."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import drive_bots_standalone as D  # noqa: E402


def synth(n=3000, seed=7, start=2000.0, vol=4.0):
    rng = np.random.default_rng(seed)
    drift = np.repeat(rng.choice([-0.8, 0.0, 0.8], size=n // 250 + 1), 250)[:n]
    steps = rng.normal(drift[:, None] / 4, vol / 2, size=(n, 4))
    path = start + np.cumsum(steps.ravel()).reshape(n, 4)
    o = np.r_[start, path[:-1, 3]]
    h = np.maximum(path.max(axis=1), o)
    lo = np.minimum(path.min(axis=1), o)
    c = path[:, 3]
    idx = pd.date_range("2025-01-06 00:00", periods=n, freq="1h")
    d = pd.DataFrame(dict(open=o, high=h, low=lo, close=c), index=idx)
    d["srv"] = D.server_time(idx)
    return d


DATA = synth()
CASES = [("goldtrend", {}), ("ict_sweep", {}), ("hybrid", {}), ("raja", {}), ("fib", {}),
         ("architecture", {"loose": True, "scaled": True})]


def key(t):
    return (t["k_in"], t["k_out"], t["side"], round(t["entry"], 6), round(t["exit"], 6), t["reason"])


def ekey(t):
    return (t["k_in"], t["side"], round(t["entry"], 6), round(t["sl0"], 6), round(t["tp0"] or 0.0, 6))


def poisoned_cut(t, fib: bool, shock: float):
    """Data up to and including the entry bar, whose high/low/close are replaced by a made-up $25 shock (only
    the open is known when a market order fills).  A stop-entry bot keeps enough range to reach its stop."""
    d = DATA.iloc[:t["k_in"] + 1].copy()
    o = d.open.iloc[-1]
    c = o + shock
    hi, lo = max(o, c), min(o, c)
    if fib:
        hi, lo = (max(hi, t["entry"]), lo) if t["side"] == 1 else (hi, min(lo, t["entry"]))
    d.iloc[-1, d.columns.get_indexer(["high", "low", "close"])] = [hi, lo, c]
    return d


@pytest.mark.parametrize("name,kw", CASES)
def test_truncation_no_lookahead(name, kw):
    """(1) Cut right after each sampled entry and wipe the entry bar: every entry up to the cut must be the same,
    so no decision used a bar it could not have seen.  (2) Plain cuts: finished trades must be identical."""
    fn = D.STRATEGIES[name]
    full = fn(DATA, **kw)
    assert len(full) >= 3, f"{name}: synthetic data should give trades"
    sample = full[:: max(1, len(full) // 12)]
    for t in sample:
        for shock in (25.0, -25.0):
            part = fn(poisoned_cut(t, name == "fib", shock), **kw)
            assert [ekey(x) for x in part] == [ekey(x) for x in full if x["k_in"] <= t["k_in"]], (name, t["k_in"])
    for cut in (1500, 2600):
        part = fn(DATA.iloc[:cut].copy(), **kw)
        done = [key(x) for x in part if x["reason"] != "eod" and x["k_out"] < cut - 1]
        assert done == [key(x) for x in full if x["k_out"] < cut - 1][:len(done)], (name, cut)


@pytest.mark.parametrize("name,kw", CASES)
def test_entries_are_next_bar_or_later(name, kw):
    for t in D.STRATEGIES[name](DATA, **kw):
        assert t["k_out"] >= t["k_in"] >= 1
        if name != "fib":                      # market entries fill at the entry bar's open
            assert t["entry"] == pytest.approx(DATA.open.iloc[t["k_in"]])


def test_raja_armed_signals_need_no_future_bar():
    """RAJA arms a signal and enters 1-2 bars later: check the arming itself with data ending at that bar."""
    D.TRACE = []
    D.raja(DATA)
    armed = list(D.TRACE)
    assert len(armed) >= 5
    for a in armed[:: max(1, len(armed) // 12)]:
        D.TRACE = []
        D.raja(DATA.iloc[:a[0] + 1].copy())
        assert a in D.TRACE, a
    D.TRACE = None


def test_architecture_setups_need_no_future_bar():
    import ea_design_gold as e
    old = (e.SCALED, e.DROP)
    e.SCALED, e.DROP = True, set(e.LOOSE)
    try:
        def sets(d):
            h1 = d[["open", "high", "low", "close"]]
            return e.setups(h1, pd.Timedelta("1h"), e.h1_features(h1), e.h4_features(e.resample(h1, "4h"), h1))
        full = sets(DATA)
        assert len(full) >= 5
        for s in full[:: max(1, len(full) // 10)]:
            k = DATA.index.get_loc(s["t_close"] - pd.Timedelta("1h"))
            part = sets(DATA.iloc[:k + 1])
            assert part and part[-1]["t_close"] == s["t_close"] and part[-1]["side"] == s["side"]
            assert part[-1]["trig"] == pytest.approx(s["trig"]) and part[-1]["atr"] == pytest.approx(s["atr"])
    finally:
        e.SCALED, e.DROP = old


def test_waka_signal_uses_closed_bars_only():
    c = DATA.close.values
    a, _ = D.waka_signals(c)
    b, _ = D.waka_signals(c[:1500])
    assert (a[:1500] == b).all()


def test_stop_checked_before_target_and_gap_fill():
    o = np.array([100.0, 100.0, 95.0])
    h = np.array([100.0, 106.0, 96.0])
    lo = np.array([100.0, 94.0, 90.0])
    p = D.Pos(1, 100.0, 97.0, 105.0, 0, 3.0)
    assert D.check_bar(p, o, h, lo, 0, first=True) is None
    assert D.check_bar(p, o, h, lo, 1, first=False) == (97.0, "sl")      # both touched: stop wins
    p2 = D.Pos(1, 100.0, 97.0, 105.0, 0, 3.0)
    assert D.check_bar(p2, o, h, lo, 2, first=False) == (95.0, "sl")     # gap below stop: fill at open


def test_cost_and_day_stop_in_account():
    d = synth(200)
    tr = [dict(k_in=10 + 2 * i, k_out=11 + 2 * i, side=1, entry=100.0, exit=97.0, sl0=97.0, tp0=106.0,
               size_dist=3.0, move=-3.0, mae=3.0, reason="sl") for i in range(8)]
    res, k = D.account(tr, d, cost=0.40)
    assert k.r.iloc[0] == pytest.approx((-3.0 - 0.40) / 3.0)
    # each loss is ~$34.0; after 5 losses (-$170 <= -$150) the rest of that server day is blocked
    days = k.day_in.nunique()
    assert res["trades"] < 8 or days > 1
    assert res["skipped_by_day_stop"] == 8 - res["trades"]


def test_waka_martingale_lots():
    lots = [0.2]
    for lvl in range(2, 10):
        lots.append(lots[-1] * D.waka_mult(lvl))
    assert lots[:5] == pytest.approx([0.2, 0.2, 0.4, 0.8, 1.6])
    assert sum(lots) > 20                                                  # ~27 lots on a $10K account
