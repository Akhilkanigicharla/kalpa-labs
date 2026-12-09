"""A443: the EA's ML gate. (1) The exported tree arrays give the trained ensemble's probability (ml_export walk).
(2) CMixEngine.MlFeatures + CMlGate.DayAtr/DayAdx, transcribed line for line, give ml_meta.features() on random minutes
(all inputs except the two track-record inputs, which the EA takes from the account's own closed trades)."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import ml_export as X  # noqa: E402
import ml_meta as M  # noqa: E402

EX = ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution"
MIX, GATE, MODEL = ((EX / f).read_text() for f in ("CMixEngine.mqh", "CMlGate.mqh", "CMlGate_model.mqh"))


def _m1(days=330, seed=4):
    rng = np.random.default_rng(seed); out = []; p = 1500.0
    for k in range(days):
        day = pd.Timestamp("2020-01-01") + pd.Timedelta(days=k)
        if day.weekday() >= 5:
            continue
        n = 60 * 22; r = rng.normal(0, 0.35, n).cumsum() + p; p = r[-1]
        t = day + pd.to_timedelta(np.arange(60, 60 + n), "min")
        out.append(pd.DataFrame(dict(open=np.r_[r[0], r[:-1]], high=r + abs(rng.normal(0, .2, n)), low=r - abs(rng.normal(0, .2, n)), close=r), index=t))
    return pd.concat(out)


def _day_atr(d, k):
    h, l, c = d.high.values, d.low.values, d.close.values; s = 0.0
    for j in range(k - 13, k + 1):
        tr = h[j] - l[j]
        if j > 0:
            tr = max(tr, abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1]))
        s += tr
    return s / 14.0


def _day_adx(d, k, n=14):
    h, l, c = d.high.values, d.low.values, d.close.values; st = sp = sm = 0.0; dx = np.zeros(k + 1)
    for j in range(1, k + 1):
        up, dn = h[j] - h[j - 1], l[j - 1] - l[j]; pdm = up if (up > dn and up > 0) else 0.0; mdm = dn if (dn > up and dn > 0) else 0.0
        tr = max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1])); q = j - 1
        if q < n:
            st += tr; sp += pdm; sm += mdm
        else:
            st = st - st / n + tr; sp = sp - sp / n + pdm; sm = sm - sm / n + mdm
        if q >= n - 1:
            pdi = 100 * sp / st if st else 0; mdi = 100 * sm / st if st else 0; dx[q] = 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi > 0 else 0
    a = dx[n - 1:2 * n - 1].mean()
    for q in range(2 * n - 1, k):
        a = (a * (n - 1) + dx[q]) / n
    return a


def _mql_features(m, ti, side, dist, news):
    idx = m.index; c0 = m.close.values[idx.searchsorted(ti, "left") - 1]
    d = m.resample("1D").agg(M.AGG).dropna(); d = d[d.index < ti.normalize()]; k = len(d) - 1
    A = _day_atr(d, k); x = [np.nan] * 23
    x[1] = side; x[2] = 0 if ti.hour < 10 else (1 if ti.hour < 16 else 2); x[3] = ti.hour; x[4] = ti.weekday(); x[5] = dist
    x[6] = dist / A; x[7] = A / c0 * 100; x[8] = _day_adx(d, k)
    x[9] = side * (c0 - d.close.values[k - 49:k + 1].mean()) / A; x[10] = side * (c0 - d.close.values[k - 199:k + 1].mean()) / A
    for r, sec in enumerate((3600, 4 * 3600, 86400, 5 * 86400, 20 * 86400)):
        j = idx.searchsorted(ti - pd.Timedelta(seconds=sec), "left") - 1; x[11 + r] = side * (c0 - m.close.values[j]) / A
    h4 = m.resample("4h").agg(M.AGG).dropna(); h4 = h4[h4.index <= ti - pd.Timedelta("4h")].iloc[-800:]
    hh, ll, cc = h4.high.values, h4.low.values, h4.close.values; s = prev = start = 0
    for q in range(len(h4)):
        up = q >= 20 and cc[q] > hh[q - 20:q].max(); dn = q >= 20 and cc[q] < ll[q - 20:q].min()
        xl = q >= 10 and cc[q] < ll[q - 10:q].min(); xs = q >= 10 and cc[q] > hh[q - 10:q].max()
        if s == 1 and xl:
            s = 0
        elif s == -1 and xs:
            s = 0
        if s == 0:
            s = 1 if up else (-1 if dn else 0)
        if q > 0 and s != prev:
            start = q
        prev = s
    x[16] = side * s; x[17] = len(h4) - 1 - start
    c5 = m.close.resample("5min").last().dropna(); c5 = c5[c5.index <= ti - pd.Timedelta("5min")].values[-5761:]
    lr = np.diff(np.log(c5)); x[18] = lr[-288:].std(ddof=1) / lr.std(ddof=1)
    tis = np.datetime64(ti, "s"); kn = np.searchsorted(news, tis, "right")
    x[19] = min((tis - news[kn - 1]).astype(np.int64) / 3600, 720.0) if kn > 0 else 720.0
    x[20] = min((news[kn] - tis).astype(np.int64) / 3600, 720.0) if kn < len(news) else 720.0
    return x


def test_features_match_research_except_track_record():
    m = _m1(); news = np.array(["2020-09-04T15:30:00", "2020-10-02T15:30:00", "2020-11-06T16:30:00"], dtype="datetime64[s]")
    rng = np.random.default_rng(2); tis = sorted(rng.choice(m.index[m.index > pd.Timestamp("2020-10-25")], 40, replace=False))
    t = pd.DataFrame(dict(strategy="X 5min entry, H4 exit", t_in=tis, t_out=[x + pd.Timedelta("1h") for x in tis],
                          side=np.where(rng.random(40) > .5, "buy", "sell"), r=0.0))
    dist = rng.uniform(2, 8, 40); px = m.close.values[m.index.searchsorted(pd.DatetimeIndex(tis))]
    t["entry"] = px; t["stop"] = px - np.where(t.side == "buy", 1, -1) * dist
    F = M.features(m, t, news)[M.FEATS_A]
    for i in range(40):
        x = _mql_features(m, pd.Timestamp(tis[i]), 1.0 if t.side[i] == "buy" else -1.0, dist[i], news)
        for f in range(1, 21):
            assert math.isclose(x[f], float(F.iloc[i, f]), rel_tol=1e-7, abs_tol=1e-7), (i, M.FEATS_A[f], x[f], F.iloc[i, f])


def test_exported_trees_equal_the_trained_ensemble():
    import json
    rep = json.loads((ROOT / "reports" / "ml-export-2026-12-09.json").read_text())
    assert rep["max_abs_diff"] < 1e-6 and rep["trees"] == [300, 300, 400]
    for tag in ("LG", "XG", "ET"):
        assert f"const int MLG_{tag}_ROOT[]" in MODEL
    assert "MLG_NEWS_UTC[]" in MODEL and "MLG_BASE[]" in MODEL


def test_walker_rules_match_the_python_walker():
    nodes = [dict(f=0, t=1.5, l=1, r=2, v=0, mode=1, dl=1, cat=0, nz=0), dict(f=-1, t=0, l=-1, r=-1, v=1.0, mode=1, dl=0, cat=0, nz=0),
             dict(f=-1, t=0, l=-1, r=-1, v=2.0, mode=1, dl=0, cat=0, nz=0)]
    assert X.walk(nodes, 0, [1.0]) == 1.0 and X.walk(nodes, 0, [2.0]) == 2.0 and X.walk(nodes, 0, [float("nan")]) == 1.0
    assert "((float)v < (float)T[i])" in GATE and "((C[i] >> (int)v) & 1) == 1" in GATE and "MathAbs(v) <= 1e-35" in GATE


def test_gate_wiring():
    assert "input bool     inp_MixMLGate         = false;" in MIX
    assert "if(!MlPass(i, dside, ddist, bar)) return;" in MIX and "if(!MlPass(i, pside, pdist, bar)) return;" in MIX
    assert "bool ok = (p >= b);" in MIX and "HistPush((datetime)HistoryDealGetInteger(trans.deal, DEAL_TIME), i, m_s[i].last_r);" in MIX
    for sz in ("10K", "100K"):
        p = (ROOT / "ea" / "phase5" / "presets" / f"Demo_v12_{sz}.set").read_text()
        assert "inp_MixMLGate=true" in p and "inp_W_EMT=1.0" in p and "inp_W_OBStrong=1.0" in p
