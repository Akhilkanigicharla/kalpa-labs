"""Reel patterns / order-block strength as agree filters on the bot's entries (T0040-T0044): the agree rule, the scores,
the verdict and every pattern detector on hand-made H1 bars."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_patterns_ob as R  # noqa: E402

T0 = pd.Timestamp("2020-01-06 00:00")


def bars(rows, atr=1.0):
    """H1 bars from (open, high, low, close) rows, flat ATR and SMA so only the shapes matter."""
    o, h, l, c = (np.array(x, float) for x in zip(*rows))
    b = pd.DataFrame(dict(open=o, high=h, low=l, close=c), index=pd.date_range(T0, periods=len(rows), freq="1h"))
    b["atr"] = atr; b["sma"] = b.close.rolling(3, min_periods=1).mean()
    return b


def trades(rows):
    t = pd.DataFrame(rows, columns=["t_in", "side", "entry", "stop", "r"]); t["t_in"] = pd.to_datetime(t.t_in)
    t["s"] = np.where(t.side == "buy", 1, -1); t["setup"] = "x"
    return t


def test_agree_window_side_and_no_look_ahead():
    t = trades([("2020-01-06 10:00", "buy", 100, 99, 1.0), ("2020-01-06 10:00", "sell", 100, 101, 1.0), ("2020-01-06 20:00", "buy", 100, 99, 1.0)])
    ev = pd.DataFrame(dict(t=pd.to_datetime(["2020-01-06 07:00", "2020-01-06 21:00"]), s=[1, 1]))
    assert list(R.agree(t, ev, 4)) == [True, False, False]          # 3 h before: in; the sell disagrees; event 1 h after: no look-ahead
    assert list(R.agree(t, ev, 2)) == [False, False, False]
    assert list(R.agree(t, ev, 4, same=False)) == [False, True, False]


def test_score_profit_factor_drawdown_and_doubled_spread():
    t = trades([("2017-01-02", "buy", 100, 98, 2.0), ("2019-01-02", "buy", 100, 98, -1.0), ("2025-01-02", "sell", 100, 102, -1.0)])
    s = R.score(t)
    assert s["trades"] == 3 and s["pf"] == 1.0 and s["r"] == 0.0 and s["usd_10k"] == 0.0 and s["max_dd_usd"] == 60.0
    assert s["r_before_2018"] == 2.0 and s["r_after_2018"] == -1.0 and s["r_last_2y"] == -1.0 and s["n_last_2y"] == 1
    assert s["r_doubled_spread"] == -0.1                           # $0.20 more against a $2 stop costs 0.1R a trade


def test_verdict_rules():
    base = dict(r=0.10)
    good = dict(trades=300, r=0.20, r_before_2018=0.1, r_after_2018=0.2, r_last_2y=0.1, r_doubled_spread=0.15)
    assert R.verdict(good, base, 0.97) == "helps"
    assert R.verdict(good, base, 0.90) == "no clear gain"
    assert R.verdict({**good, "r_last_2y": -0.01}, base, 0.99) == "no clear gain"
    assert R.verdict({**good, "trades": 150}, base, 0.99) == "not enough trades"
    assert R.verdict({**good, "r": 0.05}, base, 0.5) == "hurts"
    assert R.beats_random(np.array([0.0] * 50 + [1.0] * 50), np.array([1.0] * 10)) >= 0.99


def test_candles_hammer_engulfing_and_morning_star():
    down = [(14, 14.2, 13, 13.1), (13.1, 13.2, 12, 12.1), (12.1, 12.2, 11, 11.1), (11.1, 11.2, 10, 10.1)]
    ev = R.candle_events(bars(down + [(10.1, 10.45, 8, 10.4)]))     # long lower wick after three lower closes
    assert list(ev["hammer / shooting star"].s) == [1]
    ev = R.candle_events(bars(down + [(10.0, 11.5, 9.9, 11.4)]))     # up body engulfs the last down body, below the SMA
    assert list(ev["engulfing"].s) == [1] and ev["engulfing"].t.iloc[0] == T0 + pd.Timedelta("5h")
    ev = R.candle_events(bars(down[:2] + [(12.1, 12.2, 11.0, 11.1), (11.05, 11.15, 10.95, 11.0), (11.0, 11.9, 10.9, 11.8)]))
    assert list(ev["morning / evening star"].s) == [1]
    up = [(10, 11, 9.9, 10.9), (10.9, 12, 10.8, 11.9), (11.9, 13, 11.8, 12.9), (12.9, 13.0, 12.8, 12.95), (12.95, 13.0, 12.0, 12.1)]
    assert list(R.candle_events(bars(up))["morning / evening star"].s) == [-1]


def test_pivots():
    h = np.array([1, 2, 3, 9, 3, 2, 1, 2, 3], float)
    ph, pl = R.pivots(h, h, 3)
    assert list(ph) == [3] and list(pl) == []


def zigzag(points, step=0.5):
    """Bars walking straight between turning points (each bar 1 step), wicks 0.05 around open/close."""
    path = [points[0]]
    for a, b in zip(points[:-1], points[1:]):
        n = max(int(round(abs(b - a) / step)), 1)
        path += list(np.linspace(a, b, n + 1)[1:])
    return bars([(p0, max(p0, p1) + 0.05, min(p0, p1) - 0.05, p1) for p0, p1 in zip(path[:-1], path[1:])])


def test_double_bottom_and_head_and_shoulders():
    ev = R.chart_events(zigzag([20, 10, 15, 10.2, 18]))
    assert 1 in set(ev["double bottom / triple top"].s)
    ev = R.chart_events(zigzag([10, 15, 12, 18, 12, 15.2, 8]))
    assert -1 in set(ev["inverse H&S / H&S"].s)
    ev = R.chart_events(zigzag([20, 15, 18, 12, 18, 14.8, 22]))
    assert 1 in set(ev["inverse H&S / H&S"].s)


def test_bull_flag():
    pole = [(10 + i, 11 + i, 9.9 + i, 11 + i) for i in range(9)]                  # 9 strong up bars: pole 8+ ATR
    flag = [(18.8, 19.0, 18.3, 18.5)] * 6                                           # tight pause under the pole top
    ev = R.chart_events(bars(pole + flag + [(18.5, 19.6, 18.4, 19.5)]))             # close above the flag high
    assert list(ev["bull / bear flag"].s) == [1]


def test_descending_triangle():
    ev = R.chart_events(zigzag([10, 20, 10, 17, 10.1, 14, 6]))
    assert -1 in set(ev["descending triangle"].s)


def test_in_zone():
    z = pd.DataFrame(dict(t0=pd.to_datetime(["2020-01-06 04:00"]), t1=pd.to_datetime(["2020-01-07 04:00"]), lo=[99.0], hi=[100.0], s=[1], tier=["strong"]))
    t = trades([("2020-01-06 10:00", "buy", 99.5, 98, 1), ("2020-01-06 10:00", "buy", 101, 98, 1), ("2020-01-06 10:00", "sell", 99.5, 101, 1),
                ("2020-01-08 10:00", "buy", 99.5, 98, 1), ("2020-01-06 03:00", "buy", 99.5, 98, 1)])
    assert list(R.in_zone(t, z)) == [True, False, False, False, False]


def test_ob_zones_strong_demand():
    rows = [(10, 10.5, 9.5, 10)] * 15 + [(10.4, 10.5, 9.9, 10.0), (10.0, 11.2, 9.95, 11.1), (11.1, 12.2, 11.0, 12.1), (12.1, 13.0, 12.0, 12.9)] + [(12.9, 13, 12.5, 12.8)] * 5
    z = R.ob_zones(bars(rows))
    d = z[(z.s == 1) & (z.tier == "strong")]
    assert len(d) == 1 and d.lo.iloc[0] == 9.9 and d.hi.iloc[0] == 10.5


def test_saved_list_mode_runs_on_repo_lists(tmp_path):
    res = R.main(None, tmp_path / "out.json")
    assert (tmp_path / "out.json").exists() and res["bases"]["B1 v1.5 core (5 setups v1.5 runs without a brain block)"]["trades"] > 4000
    for f in res["saved_list_mode"].values():
        assert all(v["kept"]["trades"] <= 4806 for k, v in f.items() if isinstance(v, dict) and "kept" in v)
    assert res["price_mode"].startswith("not run")


def test_steady_trend_gives_no_reversal_patterns():
    ev = R.chart_events(zigzag([10, 40], step=0.3))
    for name in ("double bottom / triple top", "inverse H&S / H&S", "descending triangle"):
        assert len(ev[name]) == 0


def test_price_mode_runs_end_to_end_on_a_random_walk(tmp_path):
    rng = np.random.default_rng(1); n = 60 * 24 * 40
    t = pd.date_range("2020-03-02", periods=n, freq="1min"); c = 1600 + np.cumsum(rng.normal(0, 0.15, n))
    d = pd.DataFrame(dict(time_srv=t, open=c, high=c + 0.1, low=c - 0.1, close=c)); p = tmp_path / "m1.parquet"; d.to_parquet(p, index=False)
    res = R.main(str(p), tmp_path / "out.json")["price_mode"]
    assert res["prices"].startswith("2020-03-02")
    assert {k.split()[0] for k in res if k != "prices"} == {"T0042", "T0043", "T0044"}
    assert all("judged" in v for k, v in res.items() if k != "prices")
