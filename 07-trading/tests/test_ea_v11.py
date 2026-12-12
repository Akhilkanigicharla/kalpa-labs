"""A463: the EA's new families (CMixEngine.mqh VpSignal, EmtSignal/EmtSetup, ObSignal/ObStrong), transcribed line for line,
give the same entries, sides, stops and targets as the research code on random minute data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import exhaustion_mean as EM  # noqa: E402
import new_families as N  # noqa: E402
import ob_strength as OB  # noqa: E402
import volume_profile as VP  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
PRESETS = ROOT / "ea" / "phase5" / "presets"


def _m1(days, seed, vol=0.6, drift=0.0):
    rng = np.random.default_rng(seed); rows = []; p = 1800.0
    for k in range(days):
        day = pd.Timestamp("2021-03-01") + pd.Timedelta(days=k)
        if day.weekday() >= 5:
            continue
        for i in range(60, 60 * 23):
            o = p; p += rng.normal(drift, vol); hi = max(o, p) + abs(rng.normal(0, 0.3)); lo = min(o, p) - abs(rng.normal(0, 0.3))
            rows.append((day + pd.Timedelta(minutes=i), o, hi, lo, p))
    return pd.DataFrame(rows, columns=["t", "open", "high", "low", "close"]).set_index("t")


def _rates(df):
    return df[["open", "high", "low", "close"]].assign(time=df.index)


def _wilder(o, h, l, c):
    """WilderAtr / the inline ATR loops: seed = first bar's high-low, then a += (tr - a)/14, valid from index 13."""
    a = np.empty(len(c)); a[0] = h[0] - l[0]
    for j in range(1, len(c)):
        tr = max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1])); a[j] = a[j - 1] + (tr - a[j - 1]) / 14.0
    a[:13] = -1.0; return a


# ---------------- volume profile ----------------
def _mql_vp(m):
    h = m.resample("1h").agg(N.AGG).dropna(); d = m.resample("1D").agg(N.AGG).dropna()
    da = _wilder(d.open.values, d.high.values, d.low.values, d.close.values)
    idx = m.index.values; out = []; nxt = np.datetime64("1900-01-01")
    for k in range(24, len(h)):
        bar = h.index.values[k]; t_close = bar + np.timedelta64(1, "h")
        if t_close < nxt:
            continue
        box = h.iloc[k - 24:k]; hi, lo = box.high.max(), box.low.min()
        nd = int(np.searchsorted(d.index.values, pd.Timestamp(bar).normalize().to_datetime64()))   # days strictly before
        if nd < 15 or da[nd - 1] <= 0 or hi - lo > da[nd - 1]:
            continue
        c = h.close.iat[k]; s = 1 if c > hi else -1 if c < lo else 0
        if s == 0:
            continue
        a, b = np.searchsorted(idx, h.index.values[k - 24]), np.searchsorted(idx, bar)
        if b - a < 60:
            continue
        p = VP.poc(m.close.values[a:b], np.ones(b - a)); rg = hi - lo
        if not (lo + rg / 3 <= p < lo + 2 * rg / 3) or abs(c - p) < 1.5:
            continue
        nxt = t_close + np.timedelta64(24, "h"); out.append((int(np.searchsorted(idx, t_close)), s, p, c + s * rg))
    return out


def test_vp_matches_research():
    m = _m1(70, 3, vol=0.25); sig = VP.signals(m, np.ones(len(m)))
    res = [(int(e), int(s), round(sp, 6), round(tp, 6)) for e, s, sp, tp in zip(sig.ei, sig.side, sig.stop_px, sig.tgt_px)]
    mql = [(e, s, round(sp, 6), round(tp, 6)) for e, s, sp, tp in _mql_vp(m)]
    assert len(res) > 3 and res == mql


# ---------------- EMT ----------------
def test_emt_setup_rule_matches_research():
    m = _m1(25, 5, vol=0.9); f = EM.bars(m); st = EM.setups(f)
    o, h, l, c = (f[x].values for x in ("open", "high", "low", "close")); atr = _wilder(o, h, l, c)
    assert np.allclose(atr[100:], f.atr.values[100:], atol=1e-9)
    ema = np.empty(len(c)); ema[0] = c[0]
    for j in range(1, len(c)):
        ema[j] = ema[j - 1] + (c[j] - ema[j - 1]) * 2.0 / 10.0
    assert np.allclose(ema, f.ema.values)
    mql = []
    for k in range(13, len(f)):
        mins = f.mins.iat[k]
        if mins < 60 or mins > 22 * 60 or not np.isfinite(f.vwap.iat[k]):
            mql.append(0); continue
        ups = sum(c[j] > c[j - 1] for j in range(k - 7, k + 1)); dns = sum(c[j] < c[j - 1] for j in range(k - 7, k + 1))
        hh, ll = h[k - 11:k + 1].max(), l[k - 11:k + 1].min(); rg = max(h[k] - l[k], 1e-9)
        upw = h[k] - max(o[k], c[k]); lw = min(o[k], c[k]) - l[k]; vw = f.vwap.iat[k]
        s = -1 if (ups >= 6 and c[k] >= vw + 2 * atr[k] and h[k] >= hh and upw >= 0.5 * rg) else \
            1 if (dns >= 6 and c[k] <= vw - 2 * atr[k] and l[k] <= ll and lw >= 0.5 * rg) else 0
        mql.append(s)
    assert (np.abs(st[13:]).sum() > 3) and list(st[13:]) == mql


def test_emt_vwap_is_the_days_time_weighted_typical_price():
    i = pd.date_range("2021-03-01 01:00:00", periods=3, freq="1min")
    m = pd.DataFrame(dict(open=[1.0, 2, 3], high=[3.0, 6, 9], low=[0.0, 0, 0], close=[0.0, 0, 0]), index=i)
    import vwap_wave as VW
    assert list(VW.bands(m, np.ones(3)).vwap.round(6)) == [1.0, 1.5, 2.0]    # mean of (h+l+c)/3 = 1, 2, 3 so far


# ---------------- strong order block ----------------
def test_ob_strong_grade_matches_research():
    m = _m1(40, 9, vol=0.8, drift=0.0); b = m.resample("1h").agg(N.AGG).dropna()
    o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    atr = np.full(len(c), -1.0); a = 0.0                                   # ObSignal's loop: seed at bar 1, valid from 14
    for j in range(1, len(c)):
        tr = max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1])); a = tr if j == 1 else a + (tr - a) / 14.0
        atr[j] = a if j >= 14 else -1.0
    pc = np.r_[np.nan, c[:-1]]; tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    ra = pd.Series(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values
    assert np.allclose(atr[14:], ra[14:])
    n = 0
    for k in range(14, len(b) - 4):
        for s in (1, -1):
            g = OB.grade(o, h, l, c, ra, k, s)
            if s == 1:
                ok = c[k] < o[k] and c[k + 1] > o[k + 1] and c[k + 1] > h[k]; mv = max(c[k + 1:k + 4]) - h[k]; allc = all(c[j] > o[j] for j in range(k + 1, k + 4))
            else:
                ok = c[k] > o[k] and c[k + 1] < o[k + 1] and c[k + 1] < l[k]; mv = l[k] - min(c[k + 1:k + 4]); allc = all(c[j] < o[j] for j in range(k + 1, k + 4))
            strong = ok and mv >= 2 * atr[k] and allc
            assert strong == (g == "strong"); n += strong
    assert n >= 1


def test_mql_has_the_three_families_and_presets_turn_them_on():
    for t in ("#define MIX_N 33", "MIX_VP", "MIX_EMT", "MIX_OB", "inp_W_VolumeProfile", "inp_W_EMT", "inp_W_OBStrong",
              "m_s[q].kind == MIX_EMT ||", "23 * 3600 + 45 * 60", "if(dist < min_dist) return;", "MathAbs(oen - ost)"):
        assert t in MIX, t
    for sz in ("10K", "100K"):
        p = (PRESETS / f"Demo_v11_{sz}.set").read_text()
        assert all(f"{k}=1.0" in p for k in ("inp_W_VolumeProfile", "inp_W_EMT", "inp_W_OBStrong")) and "inp_MixLowerOneAtATime=true" in p
