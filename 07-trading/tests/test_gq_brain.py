"""A585: the quant-grade gold brain's simulator, inputs, look-ahead test and choice rule, on made-up prices."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

R = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "validation"))
pytest.importorskip("numba"); pytest.importorskip("lightgbm")
import gq_inputs as G  # noqa: E402
import gq_judge as J  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402
import no_loss_close as NL  # noqa: E402


@pytest.fixture(scope="module")
def data():
    rng = np.random.default_rng(0); idx = pd.date_range("2012-01-02", periods=560 * 1440, freq="1min"); idx = idx[(idx.weekday < 5) & (idx.hour >= 1)]; n = len(idx)
    c = 1700 + np.cumsum(rng.normal(0, .25, n)); o = np.r_[1700, c[:-1]]; w = np.abs(rng.normal(0, .12, n))
    m = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + w, low=np.minimum(o, c) - w, close=c), index=idx); v = pd.Series(rng.integers(1, 500, n).astype(float), index=idx)
    k = np.sort(rng.choice(np.arange(60000, n - 9000), 200, replace=False)); s = rng.choice([1, -1], 200); e = o[k] + np.where(s > 0, .2, 0); d = rng.uniform(4, 20, 200); x = k + rng.integers(60, 4000, 200)
    t = pd.DataFrame(dict(t_in=idx[k], t_out=idx[x], name=rng.choice(G.SETUPS, 200), side=s, entry=e, stop=e - s * d, w=1.0, risk_px=d)); t["r"] = s * (o[x] + np.where(s > 0, 0, .2) - e) / d
    return m, v, t


def _sim(m, t, ex, friday=False):
    a = np.searchsorted(m.index.values, t.t_in.values); x = np.searchsorted(m.index.values, t.t_out.values)
    return Q.manage_all(m.open.values, m.high.values, m.low.values, Q.slip_array(m.index), Q.friday_cut(m.index), a, x, t.side.values.astype(np.int64), t.entry.values, t.stop.values,
                        np.array(Q.EXITS[ex]), Q.SPREAD, Q.BUF, friday)


def test_simulator_matches_the_no_loss_close_replay(data):
    m, _, t = data; sl = Q.slip_array(m.index); a = np.searchsorted(m.index.values, t.t_in.values); x = np.searchsorted(m.index.values, t.t_out.values)
    for ex in Q.EXITS:
        r, e, *_ = _sim(m, t, ex); v = np.array(Q.EXITS[ex])
        for j in range(len(t)):
            q = NL.manage2(m.open.values, m.high.values, m.low.values, sl, int(a[j]), int(x[j]), int(t.side[j]), t.entry[j], t.stop[j], t.r[j], v, Q.SPREAD, True, Q.BUF)
            assert abs(q[0] - r[j]) < 1e-12 and q[1] == e[j]


def test_akhils_rules_hold_in_the_simulator(data):
    m, _, t = data
    for ex in "ACD":
        r, _, pk, kind, _ = _sim(m, t, ex)
        assert not ((kind == 0) & (r < 0)).any() and not ((kind == 3) & (r < 0)).any()        # the bot never closes a loser itself
        late = (pk >= 0.5) & (r < 0); assert (r[late] * t.risk_px.values[late] > -1.01).all()   # past +0.5R only a slip past the stop can lose


def test_ea_lot_rule():
    assert Q.ea_lot(25, 10) == 0.02 and Q.ea_lot(25, 30) == 0.01 and Q.ea_lot(12.5, 40) == 0.0          # 0.01 lot = $40.2 > 2 x $12.5
    assert Q.ea_lot(12.5, 40, True, 25) == 0.01 and Q.ea_lot(12.5, 60, True, 25) == 0.0 and Q.ea_lot(500, 5) == 0.10


def test_nights_and_swap():
    n = Q.nights(["2026-12-07 10:00", "2026-12-09 10:00", "2026-12-11 10:00", "2026-12-07 10:00"], ["2026-12-07 20:00", "2026-12-10 01:00", "2026-12-14 02:00", "2026-12-14 02:00"])
    assert list(n) == [0, 3, 1, 7]
    assert abs(Q.net_r(np.array([1.0]), np.array([10.0]), [1], ["2026-12-07 10:00"], ["2026-12-08 10:00"])[0] - (1 - (.126 + .2) / 10)) < 1e-12


def test_account_limits():
    ti = pd.date_range("2026-12-07 02:00", periods=14, freq="h"); t = pd.DataFrame(dict(t_in=ti, name=[f"s{i}" for i in range(14)], side=1, w=1.0, risk_px=10.0)); to = ti + pd.Timedelta("30min")
    a = Q.account(t, np.ones(14), to, to, np.ones(14), True); assert (a.why == "").sum() == 10 and (a.why == "10 a day").sum() == 4
    t2 = t.assign(name="same"); a = Q.account(t2, -np.ones(14), to, to, np.ones(14), True); assert (a.why == "").sum() == 2 and a.usd[0] == pytest.approx(-20.4)
    late = pd.DatetimeIndex(["2026-12-09"] * 14); a = Q.account(t.assign(risk_px=24.0), np.ones(14), late, late, np.ones(14), True); assert (a.why == "").sum() == 8   # 2% open risk
    a = Q.account(t.assign(risk_px=24.0), np.ones(14), late, ti, np.ones(14), True); assert (a.why == "").sum() == 10                                          # stop at entry = no open risk


def _refs():
    return dict(events=pd.date_range("2012-01-06", "2014-01-01", freq="28D"), macro=None, cot=G.cot_frame(R / "validation" / "cot-gold-managed-money-2006-2026.csv"), news=None)


def test_no_input_sees_later_prices_and_the_test_can_catch_one(data, monkeypatch):
    m, v, t = data; r, e, *_ = _sim(m, t, "A"); cl = m.index.values[e]
    bad, n = G.leak_test(m, v, t, _refs(), cl, r, n=4, days=120, workers=1); assert bad == {} and n > 50
    real = G.build
    def leaky(m_, *a, **k):
        f = real(m_, *a, **k); f["peek"] = m_.close.reindex(a[1].t_in).values; return f
    monkeypatch.setattr(G, "build", leaky); assert set(G.leak_test(m, v, t, _refs(), cl, r, n=2, days=120, workers=1)[0]) == {"peek"}


def test_release_times(tmp_path):
    d = pd.bdate_range("2026-01-05", periods=60); f = tmp_path / "m.csv"; pd.DataFrame(dict(date=d, dxy=np.arange(60) + 100., ry=np.arange(60.), us10=1.0, vix=2.0)).to_csv(f, index=False)
    x = G.macro_frame(f); fri = d[14]; assert fri.weekday() == 4
    assert G.ffill_at(x, [fri + pd.Timedelta("3D23h")]).mac_ry_lvl.iloc[0] == 13 and G.ffill_at(x, [fri + pd.Timedelta("4D")]).mac_ry_lvl.iloc[0] == 14        # Friday's yield: from Tuesday 00:00
    w = np.log(114 / 109); assert G.ffill_at(x, [fri + pd.Timedelta("4D23h")]).mac_dxy_ret5.iloc[0] != pytest.approx(w) and G.ffill_at(x, [fri + pd.Timedelta("5D")]).mac_dxy_ret5.iloc[0] == pytest.approx(w)
    c = G.cot_frame(R / "validation" / "cot-gold-managed-money-2006-2026.csv"); assert (c.index.weekday >= 0).all() and not ((c.index > "2018-12-23") & (c.index < "2019-03-09")).any()


def test_order_block_dies_only_when_its_bar_has_closed():
    h = pd.date_range("2026-01-05 01:00", periods=60, freq="h"); o = np.full(60, 100.0); c = np.full(60, 100.2); o[20], c[20] = 101, 99; o[21], c[21] = 99, 102.5; o[22], c[22] = 102.5, 103; o[23], c[23] = 103, 103.5
    o[24:30], c[24:30] = 103.5, 100.5; o[30], c[30] = 100.5, 97.0; hi, lo = np.maximum(o, c) + .1, np.minimum(o, c) - .1
    rows = [(a + pd.Timedelta(minutes=q), *v) for a, *v in zip(h, o, hi, lo, c) for q in (0, 59)]; m = pd.DataFrame([(r[0], r[1] if i % 2 == 0 else r[4], r[2], r[3], r[1] if i % 2 == 0 else r[4]) for i, r in enumerate(rows)], columns=["t", "open", "high", "low", "close"]).set_index("t")
    t = pd.DataFrame(dict(t_in=[h[30] + pd.Timedelta("30min"), h[31] + pd.Timedelta("1min")], entry=[100.0, 100.0], side=[1, 1])); same, _ = G.ob_zone_inputs(m, t, np.array([1, 1]))
    assert same[0] > 0 and same[1] == 0


def test_folds_are_purged_and_policy_uses_only_the_past():
    ti = pd.date_range("2013-01-01", "2020-12-31", freq="12h").values; end = ti + np.timedelta64(3, "D")
    for y, tr, te in MD.folds(ti, end, range(2015, 2021)):
        assert end[tr].max() < np.datetime64(f"{y}-01-01") - MD.EMBARGO and ti[te].min() >= np.datetime64(f"{y}-01-01")
    yr = pd.DatetimeIndex(ti).year.values; p = np.random.default_rng(0).normal(size=(len(ti), 4)); p[yr < 2015] = np.nan; a = J.policy(p, [0, 1, 2], yr, False); p2 = p.copy(); p2[yr == 2020] *= 9; b = J.policy(p2, [0, 1, 2], yr, False)
    assert (a[1][yr == 2019] == b[1][yr == 2019]).all() and set(np.unique(a[1][yr == 2019])) == {.5, 1., 1.5} and (a[0] != 3).all()


def test_judges_tell_luck_from_skill():
    rng = np.random.default_rng(1); X = rng.normal(size=(2000, 20)); assert 0.2 < J.pbo(X, 8) < 0.9; X[:, 0] += .2; assert J.pbo(X, 8) < 0.05
    assert J.boot(rng.normal(.3, 1, 1500), n=500) > .99 and J.boot(rng.normal(-.3, 1, 1500), n=500) < .01 and J.dsr(rng.normal(0, 1, 2000), .0005) < .5
    d = dict(profit=100, worst_drop=100, by_year={y: 0 for y in range(2017, 2025)}); v = dict(profit=200, worst_drop=105, by_year={y: 25 for y in range(2017, 2025)})
    assert J.rules(v, d, .95, 97, .1)["passed"] and not J.rules(v, d, .95, 90, .1)["passed"] and not J.rules({**v, "worst_drop": 111}, d, .95, 97, .1)["passed"]
    assert J.choose({}) is None and J.choose({"a R x": dict(profit=96, worst_drop=100), "b R x": dict(profit=90, worst_drop=50)}) == "b R x" and not J.weak_check(d, v)


def test_book_agrees_with_the_trades_it_replays(data):
    import gq_run as RUN
    m, _, t = data; sims = RUN.simulate(m, t, False); acc, _ = RUN.book(t, sims, np.zeros(len(t), int), np.ones(len(t)), True); k = (acc.why == "").values
    assert (acc.t_out >= acc.t_in).all() and (acc.t_out.values == sims["A"]["end"]).all()
    want = Q.net_r(sims["A"]["r"], t.risk_px.values, t.side.values, t.t_in.values, sims["A"]["end"]) * t.risk_px.values * acc.lot.values * 100
    assert np.allclose(acc.usd.values[k], want[k]) and acc.usd[k].min() > -60 and (acc.usd[k] < 0).any()


def test_live_clock_is_two_hours_behind_in_winter_and_three_in_summer():
    E = np.zeros((3, 10)); x = MD.live_clock(E, ["2026-12-09 15:35", "2026-07-08 15:35", "2026-12-09 01:10"], G.E10); h, w = G.E10.index("hour"), G.E10.index("wday")
    assert list(x[:, h]) == [13, 12, 23] and list(x[:, w]) == [2, 2, 1]


def test_early_years_are_added_and_later_years_stay_as_they_were(monkeypatch, capsys):
    import types

    import gq_run as RUN
    import quick_exits_v15 as QE
    base = pd.DataFrame(dict(t_in=pd.to_datetime(["2012-05-01", "2015-12-31", "2016-02-01", "2020-01-01"]), t_out=pd.to_datetime(["2012-05-02", "2016-01-02", "2016-02-02", "2020-01-02"]),
                             name="x", side=1, entry=1.0, stop=0.5, r=0.1, w=1.0))
    fake = types.SimpleNamespace(build_v20=lambda m: base[base.t_in.dt.year >= QE.FIRST].assign(r=0.1 if QE.FIRST == 2016 else 9.0)); monkeypatch.setitem(sys.modules, "quant_ml_run", fake)
    t = RUN.trade_list(None); assert list(t.r) == [9.0, 9.0, 0.1, 0.1] and QE.FIRST == 2016 and "[2, 0, 0]" in capsys.readouterr().out


def test_a_stopped_job_carries_on_and_the_trial_log_keeps_old_rows(tmp_path, monkeypatch):
    import shutil

    import gq_run as RUN
    calls = []; monkeypatch.setattr(RUN, "load", lambda o: (pd.DataFrame(dict(t_in=[1])), pd.DataFrame(dict(setup=[0])), np.zeros((1, 5)), None, None, dict(top20=[])))
    monkeypatch.setattr(RUN.MD, "walk", lambda k, X, Y, S, ti, e, st, ys: calls.append(list(ys)[0]) or np.zeros((1, 4)))
    np.savez(tmp_path / "pred_ridge_2020.npz", p=np.zeros((1, 4))); RUN.predict(tmp_path, "ridge", 2019, 2021); assert calls == [2019, 2021]
    RUN.predict(tmp_path, "ridge", 2019, 2021); assert calls == [2019, 2021] and not list(tmp_path.glob("*.tmp.npz"))
    f = tmp_path / "t.csv"; shutil.copy(R / "trials.csv", f); row = dict(profit=-5, worst_drop=9, trades=7); nm = "ridge R size only"
    RUN.write_verdicts(dict(choice=dict(pbo=.4), results={nm: dict(sel=row, weak=row, rules=dict(dsr=.1, passed=False, checks={"1 x": False, "2 y": True}))}), f)
    a, b = (R / "trials.csv").read_text().splitlines(), f.read_text().splitlines(); diff = [y for x, y in zip(a, b) if x != y]
    assert len(a) == len(b) and all("H-quant-brain-a585" in y for y in diff) and any("fail (rules 1): 2017-2024 $-5" in y for y in diff)
