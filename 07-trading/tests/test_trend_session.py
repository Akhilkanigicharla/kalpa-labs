"""A413: the Asia/London entry filter and the pullback-with-trend signal."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import new_families as N  # noqa: E402
import trend_session as T  # noqa: E402


def _m(n=60 * 24 * 6, seed=3):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0, 0.4, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.2, low=np.minimum(o, c) - 0.2, close=c), index=pd.date_range("2026-03-02", periods=n, freq="1min"))


def test_in_session_keeps_entries_before_16_00_server_time():
    m = _m(); at = lambda s: int(np.searchsorted(m.index.values, np.datetime64(s)))
    sig = N._sig(np.array([at("2026-03-02T00:05"), at("2026-03-02T15:59"), at("2026-03-02T16:00"), at("2026-03-02T23:00"), 10 ** 9]), np.ones(5, int), np.full(5, 5000), stop_dist=5.0)
    kept = T.in_session(m, sig)
    assert kept.ei.tolist() == [at("2026-03-02T00:05"), at("2026-03-02T15:59")] and T.LAST_HOUR == 15


def test_pullback_buys_dips_only_in_an_uptrend_and_sells_spikes_only_in_a_downtrend():
    m = _m(); t0 = np.array([m.index[0]], dtype="datetime64[ns]")
    up = T.pullback(m, "15min", t0, np.array([1])); dn = T.pullback(m, "15min", t0, np.array([-1])); flat = T.pullback(m, "15min", t0, np.array([0]))
    assert len(up) > 3 and set(up.side) == {1} and len(dn) > 3 and set(dn.side) == {-1} and len(flat) == 0
    b = m.resample("15min").agg(N.AGG).dropna(); sma = b.close.rolling(20).mean(); sd = b.close.rolling(20).std(ddof=0)
    ei, xi, tgt = int(up.ei.iloc[0]), int(up.xi.iloc[0]), float(up.tgt_px.iloc[0]); bar = m.index[ei] - pd.Timedelta("15min")      # the bar that closed just before the entry minute
    assert b.close[bar] < sma[bar] - 2 * sd[bar] and abs(tgt - sma[bar]) < 1e-9 and m.index[xi] == m.index[ei] + pd.Timedelta("180min")


def test_pullback_signals_do_not_change_when_later_bars_change():
    m = _m(); t0 = np.array([m.index[0]], dtype="datetime64[ns]"); a = T.pullback(m, "5min", t0, np.array([1])); m2 = m.copy(); m2.iloc[5000:] *= 1.1
    b = T.pullback(m2, "5min", t0, np.array([1])); early = lambda d: d[d.ei < 5000][["ei", "side", "tgt_px"]].reset_index(drop=True)
    assert len(early(a)) > 5 and early(a).equals(early(b)) and T.T_TFS == ("1h", "30min", "15min", "5min") and T.P_TFS == ("30min", "15min", "5min")
