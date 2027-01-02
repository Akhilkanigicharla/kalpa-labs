"""A598: the audit of the gold backtest against the real demo record (research/demo_audit*.py). Made-up prices only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import demo_audit as A  # noqa: E402
import demo_audit_data as D  # noqa: E402
import demo_audit_guards as G  # noqa: E402
import demo_audit_more as M  # noqa: E402


def bars(closes, start="2026-12-14 03:00"):
    c = np.asarray(closes, float); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.1, low=np.minimum(o, c) - 0.1, close=c), index=pd.date_range(start, periods=len(c), freq="1min"))


def test_real_record_adds_up():
    t = D.real_trades()
    assert len(t) == 44 and int((t.usd > 0).sum()) == 12 and round(float(t.usd.sum()), 2) == -250.36
    assert (t.t_out >= t.t_in).all() and set(t.side) == {1, -1}
    px = (t.side * (t.exit - t.entry) * t.lot * 100).round(2)           # money follows from the fills, bar a few cents of swap
    assert (px - t.usd).abs().max() < 0.60
    stopped = t[t.reason == "stop loss hit"]; assert ((stopped.exit - stopped.stop).abs() < 0.011).all() and (stopped.usd < 0).all()


def test_versions_by_start_time():
    assert D.version_at("2026-12-05 10:00") == "old bot" and D.version_at("2026-12-22 10:00") == "v1.9"
    assert D.version_at("2026-12-23 12:00") == "v2.0" and D.version_at("2026-12-29 10:00") == "bot off"
    assert "EMT M5" in D.rules_at("v1.5")["setups"] and "EMT M5" not in D.rules_at("v1.9")["setups"] and "EMT M5" in D.rules_at("v2.7")["setups"]
    assert D.rules_at("v1.5")["kmax"] == 1 and D.rules_at("v1.7")["kmax"] == 2 and D.rules_at("v2.1")["risk"] == 0.25
    t = D.real_trades(); assert (t.ran_on.str.replace("old bot", "old bot (27 Nov build)") == t.version).all()


def test_walk_stop_before_target_and_gap():
    m = bars([100, 100.5, 101, 99, 98, 105]); o, h, l = m.open.values, m.high.values, m.low.values
    px, i, kind, _ = D.walk(o, h, l, 0, 5, 1, 100.2, 99.5, 101.05)      # buy: minute 2 touches the target, minute 3 the stop
    assert (kind, i, px) == ("target", 2, 101.05)
    m = bars([100, 100, 97, 97]); o, h, l = m.open.values, m.high.values, m.low.values
    px, i, kind, _ = D.walk(o, h, l, 0, 3, 1, 100.2, 99.0, float("nan"))
    assert kind == "stop" and i == 2 and px == 99.0                      # stop inside the minute fills at the stop
    m = bars([100, 100, 97, 96, 96]); o, h, l = m.open.values, m.high.values, m.low.values
    px, i, kind, _ = D.walk(o, h, l, 0, 4, -1, 100.0, 104.0, float("nan"))
    assert kind == "own close" and i == 4 and abs(px - (96 + D.SPREAD)) < 1e-9   # a sell is bought back at bid + spread


def test_walk_his_rule_moves_the_stop_past_entry_plus_costs():
    m = bars([100, 101.2, 100.2, 99.0, 99.0]); o, h, l = m.open.values, m.high.values, m.low.values
    px, i, kind, peak = D.walk(o, h, l, 0, 4, 1, 100.2, 98.2, float("nan"), steps=A.RULE)
    assert kind == "moved stop" and peak >= 0.5 and abs(px - (100.2 + 2 * D.SPREAD + 0.10)) < 1e-9
    px0, _, kind0, _ = D.walk(o, h, l, 0, 4, 1, 100.2, 98.2, float("nan"))
    assert kind0 == "own close" and px0 < 100.2                           # without the rule the same trade ends in loss


def test_splice_moves_futures_onto_spot():
    spot = bars(3600 + np.cumsum(np.r_[0, np.sin(np.arange(2879) / 30.0)]), "2026-12-10 03:00")
    fut = spot + 25.0; cutoff = spot.index[1500]
    real = pd.DataFrame(dict(in_srv=[spot.index[2000]], out_srv=[spot.index[2100]], side=[-1], entry=[float(spot.open.iloc[2000])], exit=[float(spot.open.iloc[2100]) + D.SPREAD]))
    out, info = D.splice(spot[spot.index <= cutoff], fut[fut.index >= spot.index[600]], real)
    assert len(out) == len(spot) and info["fills_used"] == 2
    assert float((out.close - spot.close).abs().max()) < 0.05


def test_match_names_and_pairs():
    assert A.key("MSNR fresh_v short H2") == "fresh_v short 2h" and A.key("Pullback M5") == "Pullback M5"
    t0 = pd.Timestamp("2026-12-23 09:55")
    real = pd.DataFrame(dict(t_in=[t0], setup=["Pullback M5"], ran_on=["v1.9"], usd=[-6.9], reason=["stop loss hit"], side=[-1], lot=[0.01], entry=[3603.6], stop=[3610.5],
                             in_srv=[t0], out_srv=[t0 + pd.Timedelta("18min")]))
    sim = pd.DataFrame(dict(name=["Pullback M5", "Pullback M5", "Pullback M15"], side=[-1, 1, -1], t_in=[t0 + pd.Timedelta("5min"), t0, t0], t_out=[t0 + pd.Timedelta("30min")] * 3,
                            entry=[3603.9, 3603.6, 3603.6], stop=[3610.9, 3597.0, 3615.0], exit=[3610.9, 3597.0, 3615.0], r=[-1.0, -1.0, -1.0]))
    mt, extra = A.match(real, sim)
    assert mt.in_test.iat[0] == "yes" and mt.mins_apart.iat[0] == 5 and mt.test_usd.iat[0] == -7.0 and len(extra) == 2


def path(n, a, b, c):
    return bars(np.r_[np.full(100, a), np.full(100, b), np.full(n - 200, c)], "2026-12-17 03:00")   # Thursday; Friday 22:00 is inside


def test_news_cut_closes_losers_first_until_the_jump_fits():
    m = path(600, 3600.0, 3610.0, 3605.0)                                # three buys: one ahead, two behind when the cut comes
    t = pd.DataFrame(dict(t_in=[m.index[10], m.index[150], m.index[250]], t_out=[m.index[500]] * 3, side=[1, 1, 1], entry=[3600.2, 3610.2, 3605.2],
                          stop=[3590.0, 3600.0, 3595.0], lot=[0.01, 0.01, 0.01], usd=[50.0, 50.0, 50.0]))
    cuts = G.cut_times(m.index, pd.DatetimeIndex([m.index[300] + pd.Timedelta(minutes=G.NEWS_MIN)]), True, False)
    g = G.replay(m, t, cuts)                                             # 3% of $3,605 on 0.01 lot = $108; room $200 -> one position stays
    assert list(g.cut) == ["", "news", "news"] and g.usd_g.iat[0] == 50.0
    assert abs(g.usd_g.iat[1] + 5.2) < 1e-6 and abs(g.usd_g.iat[2] + 0.2) < 1e-6 and g.t_out_g.iat[1] == m.index[300]


def test_friday_cut_keeps_the_weekend_gap_inside_3_percent():
    m = path(3000, 3600.0, 3590.0, 3595.0)
    t = pd.DataFrame(dict(t_in=[m.index[5], m.index[150], m.index[250]], t_out=[m.index[-1]] * 3, side=[-1, -1, -1], entry=[3600.0, 3590.0, 3595.0],
                          stop=[3610.0, 3600.0, 3605.0], lot=[0.01, 0.01, 0.01], usd=[20.0, 20.0, 20.0]))
    g = G.replay(m, t, G.cut_times(m.index, pd.DatetimeIndex([]), False, True))
    assert list(g.cut) == ["", "friday", ""] and abs(g.usd_g.iat[1] + 5.2) < 1e-6   # 3 x $135 > $300: one goes, a loser first
    assert pd.Timestamp(g.t_out_g.iat[1]) == pd.Timestamp("2026-12-18 22:00")


def test_win_rate_split_tells_scratch_wins_from_real_ones():
    usd = np.array([0.4, 0.4, 0.4, 30.0, -10.0, -10.0]); r = np.array([0.06, 0.06, 0.06, 3.0, -1.0, -1.0])
    d = M.split(usd, r, np.full(6, 0.01))
    assert d["win_pct"] == 66.7 and d["real_win_pct"] == 16.7 and d["scratch_win_pct"] == 50.0
    assert d["avg_scratch_win"] == 0.4 and d["avg_loss"] == -10.0 and d["usd"] == 11 and d["usd_from_scratch_wins"] == 1


def test_clip_exit_keeps_trades_whose_exit_is_past_the_file():
    import demo_audit_why as W
    sig = pd.DataFrame(dict(ei=[1, 5, 8], side=[1, -1, 1], xi=[4, 10, 25]))
    out, late = W.clip_exit(sig, 10)
    assert late == 2 and list(out.xi) == [4, 9, 9] and list(sig.xi) == [4, 10, 25]


def test_day_gaps_runs_through_each_days_fills():
    idx = pd.to_datetime(["2026-12-10 10:00", "2026-12-14 09:00", "2026-12-14 15:00", "2026-12-16 11:00"])
    p = pd.DataFrame(dict(gap=[3.0, 10.0, 12.0, 20.0], src=["oanda", "fill", "fill", "fill"]), index=idx)
    xs, ys = D.day_gaps(p, pd.Timestamp("2026-12-11 20:00"), 4.0)
    assert list(ys) == [4.0, 11.0, 20.0] and len(xs) == 3
    at = lambda t: float(np.interp(pd.DatetimeIndex([t]).as_unit("ns").asi8.astype(float), xs, ys)[0])
    assert at("2026-12-14 12:00") == 11.0 and 11.0 < at("2026-12-15 12:00") < 20.0 and at("2026-12-30 00:00") == 20.0


def test_parts_keeps_a_target_hit_inside_the_exit_minute():
    # one buy: entry 100, stop 90, the list says +2R (target 120 hit inside minute 3); the walk closed it at that minute's open 112
    t = pd.DataFrame(dict(entry=[100.0], r=[2.0]))
    o = np.array([99.8, 105.0, 110.0, 112.0]); h = np.array([101.0, 106.0, 111.0, 121.0]); l = np.array([99.5, 104.0, 109.0, 111.5])
    res = [(1.2, 3, 2.1, 0, 0.0)]; slip = np.zeros(4)
    pr, fair = M.parts(t, res, np.array([0]), np.array([1]), o, h, l, np.array([10.0]), np.array([0.01]), 0.20, slip)
    assert fair[0] == 2.0 and pr["own exit in both"] == [1, -8, 0] and pr["own exits kept at the list's price"] == [1, 8]
    res = [(-1.0, 2, 0.5, 1, 0.0)]                                     # the walk met the stop first: stays as walked
    pr, fair = M.parts(t, res, np.array([0]), np.array([1]), o, h, l, np.array([10.0]), np.array([0.01]), 0.20, slip)
    assert fair[0] == -1.0 and pr["stopped in the walk only"] == [1, -30, -30]


def test_why_names_the_rule_that_dropped_a_signal():
    import demo_audit_why as W
    t = pd.Timestamp("2026-12-23 09:30"); mk = lambda **k: pd.DataFrame([dict(dict(name="Pullback M5", cfg="k2h23", side=-1, entry=3600.0, stop=3607.4, r=-1.0), **k)])
    raw = mk(t_in=t, t_out=t + pd.Timedelta("1h")); none = raw.iloc[:0]
    assert W._taken(raw, raw, "Pullback M5", -1, t, "v1.9")["step"] == "paired"
    assert W._taken(raw, none, "Pullback M5", -1, t, "v1.9")["step"] == "lot"
    busy = pd.concat([mk(t_in=t - pd.Timedelta("2h"), t_out=t + pd.Timedelta("1h")), mk(t_in=t - pd.Timedelta("1h"), t_out=t + pd.Timedelta("2h"))], ignore_index=True)
    assert W._taken(busy, busy, "Pullback M5", -1, t, "v1.9") == dict(step="full", open_in_test=2)
    assert W._taken(busy.iloc[:1], busy, "Pullback M5", -1, t, "v1.9") == dict(step="other", open_in_test=1)
