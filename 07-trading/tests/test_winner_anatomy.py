"""A362: no-look-ahead and correctness tests for research/winner_anatomy.py.
Truncation test: features computed on data cut just after a trade's entry bar open equal the features computed on
the full history, for every trade (so no feature, and no candidate rule built on them, can see the future)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research"))
import winner_anatomy as W  # noqa: E402


def _h1(n=2400, seed=7):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-06", periods=n, freq="h")
    c = 2000 + np.cumsum(rng.normal(0, 3, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.5, n)
    hi = np.maximum(o, c) + rng.exponential(2, n)
    lo = np.minimum(o, c) - rng.exponential(2, n)
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx)


def _trades(h1, seed=1, n=60):
    rng = np.random.default_rng(seed)
    k = np.sort(rng.choice(np.arange(700, len(h1) - 60), n, replace=False))
    strat = rng.choice(["MSNR fresh_v long 1h", "MSNR qm short 1h", "MSNR fresh_v long 2h", "EA+MSNR 1h (EA rules)"], n)
    t_in = h1.index[k]
    return pd.DataFrame(dict(t_in=t_in, t_out=t_in + pd.to_timedelta(rng.integers(1, 30, n), "h"),
                             side=np.where(np.char.find(strat.astype(str), "short") >= 0, -1, 1),
                             r=rng.normal(0.1, 1.2, n), strategy=strat))


COLS = ["atr_ratio", "h4_trend", "d1_trend", "msnr_atr", "stop_usd", "stop_frac", "session", "weekday",
        "hour_ist", "news_day", "atr_regime", "msnr_dist", "stop_band"]


def test_features_never_peek_truncation():
    h1 = _h1()
    t = _trades(h1)
    full = W.features(t, h1, news={pd.Timestamp("2025-02-07").date()})
    for i in (0, 17, 33, 59):
        ti = t.t_in.iloc[i]
        cut = h1[h1.index <= ti]                       # history up to and including the entry bar's open
        cut = cut.assign(high=cut.high.where(cut.index < ti, cut.open), low=cut.low.where(cut.index < ti, cut.open),
                         close=cut.close.where(cut.index < ti, cut.open))   # entry bar: only its open is known
        part = W.features(t.iloc[[i]], cut, news={pd.Timestamp("2025-02-07").date()})
        for c in COLS:
            a, b = full[c].iloc[i], part[c].iloc[0]
            if isinstance(a, float):
                assert (np.isnan(a) and np.isnan(b)) or np.isclose(a, b), (c, i, a, b)
            else:
                assert a == b, (c, i, a, b)


def test_future_bars_do_not_change_features():
    h1 = _h1()
    t = _trades(h1)
    a = W.features(t, h1)
    shocked = h1.copy()
    last_in = t.t_in.max()
    m = shocked.index > last_in
    shocked.loc[m, ["open", "high", "low", "close"]] *= 1.5           # wild future
    b = W.features(t, shocked)
    for c in ["atr_ratio", "msnr_atr", "stop_frac", "h4_trend", "d1_trend"]:
        x, y = a[c].values, b[c].values
        if x.dtype.kind == "f":
            assert np.allclose(x, y, equal_nan=True), c
        else:
            assert (x == y).all(), c


def test_prev_result_uses_only_closed_trades():
    t = pd.DataFrame(dict(t_in=pd.to_datetime(["2025-01-01 01:00", "2025-01-01 02:00", "2025-01-01 09:00"]),
                          t_out=pd.to_datetime(["2025-01-01 05:00", "2025-01-01 03:00", "2025-01-01 10:00"]),
                          r=[1.5, -1.0, 0.5], strategy=["A", "A", "A"]))
    assert W.prev_result(t) == ["none", "none", "win"]               # 2nd entry: 1st trade still open
    t2 = t.assign(strategy=["A", "B", "A"])
    assert W.prev_result(t2, by_strategy=False) == ["none", "none", "win"]


def test_rule_mask_and_scaling():
    f = pd.DataFrame(dict(atr_ratio=[0.5, 0.7, 0.9, 1.3], atr_regime=["low", "low", "mid", "high"],
                          session=["asia", "london", "asia", "ny_pm"]))
    r = dict(kind="drop", feature="atr_regime", value="low")
    assert W.rule_mask(f, r).tolist() == [True, True, False, False]
    assert W.rule_mask(f, r, 0.75).tolist() == [True, False, False, False]    # cut 0.8 -> 0.6
    assert W.rule_mask(f, r, 1.25).tolist() == [True, True, True, False]      # cut 0.8 -> 1.0
    assert W.rule_mask(f, dict(kind="drop", feature="session", value="asia")).tolist() == [True, False, True, False]
    assert not W.rule_mask(f, dict(kind="sizeup", feature="strategy", value="x")).any()


def test_wilson_and_bucket_stats():
    lo, hi = W.wilson(50, 100)
    assert 0.40 < lo < 0.41 and 0.59 < hi < 0.60
    df = pd.DataFrame(dict(b=["x"] * 40 + ["y"] * 40, r=[1.0] * 20 + [-1.0] * 20 + [-1.0] * 40, usd=1.0))
    s = {x["bucket"]: x for x in W.bucket_stats(df, "b")}
    assert s["x"]["avg_r"] == 0 and s["y"]["avg_r"] == -1 and s["y"]["win_rate"] == 0


def test_overlap_counts_same_side_within_2h():
    ours = pd.DataFrame(dict(t_in=pd.to_datetime(["2025-01-02 10:00", "2025-01-03 10:00"]), side=[1, -1]))
    theirs = pd.DataFrame(dict(t_in=pd.to_datetime(["2025-01-02 11:00", "2025-01-02 13:00", "2025-01-03 10:00",
                                                    "2025-01-03 09:00"]), side=[1, 1, 1, -1], r=[2.0, 2.0, -1.0, 1.0]))
    o = W.overlap(theirs, ours, 2.0)
    assert o["their_winners"] == 3
    assert abs(o["winners_coincide_2h"] - 2 / 3) < 1e-3                  # 11:00 long yes, 13:00 no, 09:00 short yes
    assert o["losers_coincide_2h"] == 0                                    # long at 10:00 vs our short: no


def test_derive_candidates_only_takes_consistent_losers():
    rng = np.random.default_rng(0)
    n = 400
    def mk(shift):
        f = pd.DataFrame({c: "a" for c in W.FEATURES}, index=range(n))
        f["session"] = np.where(np.arange(n) % 4 == 0, "asia", "london")
        f["strategy"] = "S"
        f["r"] = rng.normal(0.2, 1.0, n) + np.where(f.session == "asia", shift, 0.0)
        return f
    c = W.derive_candidates(mk(-0.8), mk(-0.8), {"S": 1.0}, {"S": 1.0})
    assert [(x["feature"], x["value"]) for x in c] == [("session", "asia")]
    assert W.derive_candidates(mk(-0.8), mk(+0.8), {"S": 1.0}, {"S": 1.0}) == []   # loses in one IS set only


def test_srv_to_utc_round_trip():
    u = pd.DatetimeIndex(["2025-01-15 14:00", "2025-07-15 14:00"])
    assert (W.srv_to_utc(W.utc_to_srv(u)) == u).all()
