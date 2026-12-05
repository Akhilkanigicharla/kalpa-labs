"""A401: the market-order simulator for the new families, the rules' no-look-ahead property, the pass rule and the passer's trade list."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import new_families as N  # noqa: E402


def _bars(close, start="2026-03-02 00:00", spread_hl=0.5):
    c = np.asarray(close, float); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + spread_hl, low=np.minimum(o, c) - spread_hl, close=c), index=pd.date_range(start, periods=len(c), freq="1min"))


def _one(m, **kw):
    sig = N._sig(np.array([kw.pop("ei", 1)]), np.array([kw.pop("side", 1)]), np.array([kw.pop("xi", len(m) - 1)]), **kw)
    return N.trades(m, np.zeros(len(m), bool), sig, 0.20)


def test_buy_pays_the_spread_on_entry_and_sell_pays_it_on_exit():
    m = _bars([100, 100, 101, 102, 103, 104, 105, 106])
    b = _one(m, stop_dist=5.0, tgt_r=1.0).iloc[0]                # entry 100.20, stop 95.20, target 105.20: high reaches it in the bar closing 105
    assert (b.entry, b.stop, b.exit) == (100.2, 95.2, 105.2) and abs(b.r - 1.0) < 1e-9
    s = _one(m, side=-1, stop_dist=5.0).iloc[0]                  # sell at 100.00, stop 105.00 on the ask: high + 0.20 >= 105
    assert s.entry == 100.0 and s.exit == 105.0 and abs(s.r + 1.0) < 1e-9


def test_stop_counts_first_when_stop_and_target_are_in_the_same_minute():
    m = _bars([100, 100, 100, 100, 100], spread_hl=6.0)          # every bar spans 94..106
    t = _one(m, stop_dist=5.0, tgt_r=1.0).iloc[0]
    assert t.exit == t.stop and t.r < 0


def test_time_exit_gate_and_minimum_risk():
    m = _bars([100, 100, 100.5, 101, 101.5, 102])
    t = _one(m, stop_dist=20.0, xi=4).iloc[0]
    assert t.exit == m.open.iloc[4] and t.t_out == m.index[4]
    closed = np.zeros(len(m), bool); closed[1] = True
    sig = N._sig(np.array([1]), np.array([1]), np.array([4]), stop_dist=20.0)
    assert len(N.trades(m, closed, sig, 0.20)) == 0             # gate shut at the entry minute: no trade
    assert len(_one(m, stop_dist=1.0)) == 0 and N.MIN_RISK == 1.50


def test_one_trade_at_a_time():
    m = _bars(np.linspace(100, 110, 40))
    sig = N._sig(np.array([1, 3, 20]), np.array([1, 1, 1]), np.array([10, 12, 30]), stop_dist=50.0)
    t = N.trades(m, np.zeros(len(m), bool), sig, 0.20)
    assert list(t.t_in) == [m.index[1], m.index[20]]


def test_donchian_signals_do_not_change_when_later_bars_change():
    rng = np.random.default_rng(1); m = _bars(2000 + np.cumsum(rng.normal(0, 0.6, 60 * 24 * 40)), start="2026-01-05 00:00")
    a = N.donchian(m, "4h"); cut = m.index[len(m) // 2]; m2 = m.copy(); m2.loc[m2.index >= cut] *= 1.2
    b = N.donchian(m2, "4h"); n = int(np.searchsorted(m.index.values, cut.to_datetime64()))
    early = lambda d: d[d.ei < n][["ei", "side", "stop_dist"]].reset_index(drop=True)
    assert len(early(a)) > 3 and early(a).equals(early(b))


def test_pass_rule():
    good = dict(trades=250, r=0.1, r_h1=0.05, r_h2=0.1, r_recent=0.2, r_stress=0.01)
    assert N.passes(good) and not N.passes(dict(good, trades=199)) and not N.passes(dict(good, r_stress=-0.002)) and not N.passes(dict(good, r_h1=None))
    assert N.passes(good, dict(r=0.05)) and not N.passes(good, dict(r=0.06))
    assert len(N.RULES) == 10 and sum(k.startswith("8b") for k in N.RULES) == 1


def test_committed_donchian_h4_list_matches_the_report():
    t = pd.read_csv(N.LISTS / "new-families-trades-donchian-h4-2009-2026.csv", parse_dates=["t_in", "t_out"])
    assert len(t) == 753 and abs(t.r.mean() - 0.141) < 0.001 and abs((t.r > 0).mean() - 0.344) < 0.001
    assert (t.t_out > t.t_in).all() and (t.t_in.diff().dropna() > pd.Timedelta(0)).all() and (t.t_in.iloc[1:].values >= t.t_out.iloc[:-1].values).all()
    buy = t.side == "buy"; pnl = (t.exit - t.entry).where(buy, t.entry - t.exit)
    assert (pnl - t.usd_001).abs().max() < 0.011 and ((t.entry - t.stop).where(buy, t.stop - t.entry) >= 1.5 - 0.006).all()
    assert t.r[t.t_in < "2018-01-01"].mean() > 0 and t.r[t.t_in >= "2018-01-01"].mean() > 0
