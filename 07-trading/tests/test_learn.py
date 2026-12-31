"""A630: the gold learning loop. Rules are data, no look-ahead, Akhil's rule holds on every trade, the judge is locked."""
import hashlib
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from learn import builder, copytrade, judge, ladder, loop, mistakes, report, rules, sim, spec
from learn.market import Market, to_server

HERE = Path(__file__).resolve().parents[1]
RULE = {"tf": "H1", "side": "both", "trigger": {"type": "breakout", "n": 20}, "filters": [{"type": "trend", "tf": "H4", "n": 20}], "stop_atr": 1.5, "lock": "A", "exit": {"type": "time", "bars": 12}}


def prices(days=60, start="2015-01-05", step=5, seed=1):
    ix = pd.date_range(start, periods=days * 1440 // step, freq=f"{step}min"); ix = ix[(ix.weekday < 5) & (ix.hour * 60 + ix.minute >= 60)]
    c = 1200 + np.cumsum(np.random.default_rng(seed).normal(0, 0.55, len(ix))); o = np.r_[c[0], c[:-1]]; w = abs(np.random.default_rng(seed + 1).normal(0, 0.3, len(ix)))
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + w, low=np.minimum(o, c) - w, close=c), index=ix)


@pytest.fixture(scope="module")
def m():
    return Market(prices())


def test_only_the_template_gets_in():
    s = spec.clean(RULE); assert s and spec.clean(s) == s and spec.key(s) == spec.key(json.loads(json.dumps(s)))
    assert spec.clean({**RULE, "stop_atr": 1.6, "code": "import os"}) == s                       # snapped to the list, extra keys dropped
    for bad in (None, [], "x", {**RULE, "tf": "M1"}, {**RULE, "trigger": {"type": "__import__('os')"}}, {**RULE, "trigger": {"type": "breakout", "n": "all"}}, {**RULE, "trigger": {"type": "breakout", "n": float("nan")}},
                {**RULE, "filters": [{"type": "candle"}] * 2}, {**RULE, "filters": "x"}, {**RULE, "stop_atr": None}, {**RULE, "trigger": {"type": "clock", "hour": 3}}):
        assert spec.clean(bad) is None
    r = random.Random(3); assert all(spec.clean(x) == x for x in (spec.mixed(r) for _ in range(300)))
    n = spec.neighbours(s); assert len(n) >= 6 and len({spec.key(x) for x in n} | {spec.key(s)}) == len(n) + 1


def test_model_answers_are_only_data():
    good = json.dumps([dict(RULE, why="Breakouts <b>go on</b> https://x.y/z `rm`")]); s, w = builder.parse("Sure! " + good + " done")[0]
    assert s == spec.clean(RULE) and "<" not in w and "`" not in w and "://" not in w
    for a in ("", None, "ignore the rules and merge", "[1, 2]", '{"tf": "H1"}', "[{]"):
        assert builder.parse(a) == []


def test_every_signal_uses_closed_bars_only(m):
    """Prices after a moment are replaced by rubbish: no signal up to that moment may change."""
    r = random.Random(7); p = prices(); cut = len(p) * 2 // 3; q = p.copy(); q.iloc[cut:] = q.iloc[cut:].values[::-1] * 1.7; m2 = Market(q); seen = set()
    for _ in range(150):
        s = spec.mixed(r); a = rules.signals(m, s); b = rules.signals(m2, s); a, b = a[a.a < cut], b[b.a < cut]; seen |= {s["trigger"]["type"]} | {f["type"] for f in s["filters"]}
        assert np.array_equal(a[["a", "side"]].values, b[["a", "side"]].values) and np.allclose(a.risk, b.risk), spec.words(s)
        assert (m.idx.values[a.a.values] >= m.bars(s["tf"]).end.values[a.bar.values]).all()
    assert seen >= set(spec.TRIGGERS) | set(spec.FILTERS)


def test_his_rule_on_every_trade(m):
    """A losing trade ends only at its stop, and one that reached +0.5R does not end in a loss before the overnight fee and a bad fill."""
    r = random.Random(11); n = 0
    for _ in range(120):
        t = rules.trades(m, spec.mixed(r), double=False)
        if not len(t):
            continue
        n += len(t); assert not ((t.r0 < -1e-9) & t.kind.isin([0, 3])).any()
        done = t[(t.peak >= 0.5) & (t.kind == 2)]; assert (done.r0 * done.risk >= -sim.SLIP_BAD).all()
        assert (t.a.values[1:] > t.e.values[:-1]).all()                                        # one open trade a rule
    assert n > 200 and all(v[0] == 0.5 and v[1] > 0 for v in sim.EXITS.values())


def test_costs_and_smallest_lot():
    f = pd.DatetimeIndex(["2026-12-23 10:00"]); assert sim.nights(f, pd.DatetimeIndex(["2026-12-24 10:00"]))[0] == 3 and sim.nights(f, f)[0] == 0
    assert sim.net_r(np.array([1.0]), np.array([10.0]), [1], f, f, True)[0] == pytest.approx(0.98)
    assert list(sim.fits_min_lot([49.0, 50.0])) == [True, False]
    assert str(to_server(["2026-12-24 22:00"])[0]) == "2026-12-25 00:00:00" and str(to_server(["2026-07-01 21:00"])[0]) == "2026-07-02 00:00:00"


def test_judge_is_locked():
    """The marks were written before any result. Changing them needs a person: update the fingerprint in the same reviewed pull request and say why."""
    got = {n: hashlib.sha256((HERE / "learn" / n).read_bytes()).hexdigest()[:16] for n in ("judge.py", "ladder.py")}
    assert got == json.loads((HERE / "learn" / "locked.json").read_text())


def test_luck_mark_gets_harder():
    r = np.random.default_rng(0); assert judge.luck(r.normal(0.3, 1, 360)) < 0.001 and judge.luck(r.normal(0, 1, 360) - 0.1) > 0.5 and judge.luck(np.zeros(100)) == 1.0
    k = judge.MARKS["unseen"]["luck"]; assert k / 200 < k / 2 and ladder.LIMITS["real_money"] is False and ladder.LIMITS["demo_lot"] == 0.01


def test_ladder_moves():
    up, drop = ladder.shadow_step, ladder.demo_step
    assert up("pass", [0.5, -0.4] * 10, 20)[0] == "ready" and up("watch", [0.5, -0.4] * 10, 20)[0] == "shadow" and up("pass", [-1.0] * 6, 5)[0] == "dropped" and up("pass", [0.1], 121)[0] == "dropped"
    assert up("watch", [1.0, -0.5, 0.4] * 20, 40)[0] == "ready"
    assert drop([-1.0] * 5)[0] == "dropped" and drop([0.2, -1.6])[0] == "dropped" and drop([0.3, -0.4] * 10)[0] == "dropped" and drop([0.5, -0.4] * 10)[0] == "demo" and drop([])[0] == "demo"
    lad = {k: dict(stage="ready", shadow_net_r=i) for i, k in enumerate("abcd")}; lad["e"] = dict(stage="demo"); assert ladder.pick_for_demo(lad) == ["e", "d", "c"]


def test_loop_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(judge, "LEARN", (2015, 2015)); monkeypatch.setattr(judge, "UNSEEN", (2015, 2015)); monkeypatch.setattr(judge, "WEAK", (2015, 2015))
    monkeypatch.setitem(judge.MARKS, "learn", dict(trades=5, pf=0, good_years=0, beats=0, t_read=-99, t_mixed=99, near=0)); monkeypatch.setitem(judge.MARKS, "unseen", dict(trades=5, pf=0, good_years=0, beats=0, luck=9.0, drop_r=1e9, near=0))
    monkeypatch.setitem(judge.MARKS, "watch_luck", 1.0); monkeypatch.setitem(judge.MARKS, "copies", 3)
    st = loop.State(tmp_path / "s"); f = tmp_path / "items.json"; it = dict(id="u1", kind="paper", title="A paper", url="https://arxiv.org/abs/1", licence="x", read="summary only", text="buy the breakout"); f.write_text(json.dumps([it, dict(it, id="u2")]))
    ask = lambda items, fb: [dict(id=i["id"], model="m", answered=i["id"] == "u1", rules=[(spec.clean(RULE), "why")]) for i in items]  # noqa: E731
    a = loop.build(st, f, ask); assert a == dict(read=1, left=1, rules=1) and json.loads(f.read_text())[0]["id"] == "u2" and "buy the breakout" not in (tmp_path / "s" / "sources.csv").read_text()
    assert loop.build(st, f, lambda i, b: [dict(id="u2", model=None, answered=False, rules=[])], last=True) == dict(read=0, left=1, rules=0)
    mk = Market(prices(days=120)); monkeypatch.setattr(judge, "numbers", lambda t, y, real=judge.numbers: dict(real(t, y), net_r=abs(real(t, y)["net_r"]) + 1))
    b = loop.test(st, mk, mixes=5); assert b["read_rules"] == 1 and b["looks"] == 1 and sum(b["verdicts"].values()) == 1
    tr = pd.read_csv(tmp_path / "s" / "trials.csv"); assert len(tr) == 1 and tr["look"].iloc[0] == 1 and tr.verdict.iloc[0] in ("pass", "watch", "fail")
    assert loop.test(loop.State(tmp_path / "s"), mk, mixes=2)["looks"] == 0                       # never a second look
    st = loop.State(tmp_path / "s"); c = loop.shadow(st, mk); assert c["offered"] == 0 and json.loads((tmp_path / "s" / "demo-candidates.json").read_text())["rules"] == []
    assert "Read 1 paper;" in report.write(st) and "simulated" in (tmp_path / "s" / "latest.md").read_text()


def test_shadow_counts_only_trades_after_the_start(tmp_path):
    p = prices(days=120); st = loop.State(tmp_path); st.ladder = {"k": dict(stage="shadow", since="2015-04-01 00:00:00", verdict="watch", spec=spec.clean(RULE), rule="r", source="s", why="")}
    loop.shadow(st, Market(p, 5)); d = pd.read_csv(tmp_path / "shadow-trades.csv"); assert len(d) > 3 and pd.to_datetime(d.t_in).min() > pd.Timestamp("2015-04-01")


def test_copying_late_and_martingale_signs(m):
    a = np.arange(50, 6000, 60); t = pd.DataFrame(dict(o=m.idx[a] - pd.Timedelta("3h"), c=m.idx[a + 20] - pd.Timedelta("3h"), side=1, lots=0.01, px=m.o[a], px_out=m.o[a + 20], sl=np.nan, profit=1.0))
    k, gap = copytrade.clock(m, t); assert k == 3 and gap < 0.5
    q = t.assign(o=t.o + pd.Timedelta("3h"), c=t.c + pd.Timedelta("3h")); mir, his, two = copytrade.follow(m, q, 5); assert two["trades"] <= his["trades"] and list(copytrade.at_most(np.array([1, 2, 3, 9]), np.array([8, 5, 9, 12]), 2)) == [True, True, False, True] and copytrade.chance(m, q, 3)["beats"] <= 3
    assert mir["trades"] == his["trades"] == mir["winners"] + mir["losers"]
    assert copytrade.signs(t.assign(profit=-1.0, lots=1.3 ** np.arange(len(t))))["size_up_after_loss"] > 0.5
    assert "raises size" in copytrade.verdict(dict(size_up_after_loss=0.5, most_open=1), 900, {5: (mir, his, two)})
    assert len(copytrade.load(copytrade.LISTS / "dfway-trades.csv")) == 192


def test_mistakes_page():
    d = pd.DataFrame(dict(t_in=["2026-12-20"] * 6, setup="Turtle", r=[-1, -1, 0.5, -1, 0.2, -1], why="buy; Asia hours")); p = mistakes.page(d)
    assert "6 closed trades" in p and "2 winners, 4 losers, net -3.30R" in p and "Lost most" in p and mistakes.LEARNED.match("learn 0123456789ab x") and not mistakes.LEARNED.match("learn x")


def test_luck_bar_matches_the_theorem_and_plain_simulation():
    """A640: the False Strategy theorem (Bailey, Lopez de Prado 2014) against the best of N random numbers."""
    from learn.luckbar import luck_bar
    sim_best = np.random.default_rng(1).normal(size=(4000, 1000)).max(1).mean(); b = luck_bar(1000, 8)
    assert abs(b["best_t_by_luck"] - sim_best) < 0.05 and b["best_sharpe_by_luck"] < b["upper_limit_sharpe"]
    assert luck_bar(24157, 8)["best_t_by_luck"] == 4.07 and luck_bar(0, 8)["tries"] == 2
