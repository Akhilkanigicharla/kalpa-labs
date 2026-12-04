"""A382: quant brain v2: 40 streams (5-minute added), 55 inputs, picks of the best 10/5/2/1%, three cross-checks.

Pass rules: research/validation/quant-brain-v2-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/quant_brain2.py /path/xauusd_M1.parquet /tmp/hx [leak|run]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import quant_brain as B  # noqa: E402

OUT = HERE.parent / "reports" / "quant-brain-v2-2026-12-05.json"
TFS = ("5min",) + B.TFS
RR, CAP, HOT = 1.0, 600_000, 20
PICKS = {"B10": 0.90, "B5": 0.95, "B2": 0.98, "B1": 0.99}
MICRO = ["m_ema50", "m_slope", "m_body", "m_range", "m_pull", "m_run10", "m_pos50", "m_comp", "m_stop_atr", "m_since", "m_zones50"]


def micro(d: pd.DataFrame, zk, top, stop) -> dict:
    """Shape of the setup on the stream's own bars, read at the bar that created it."""
    c, o, h, lo = d.close, d.open, d.high, d.low
    pc = c.shift(1); tr = pd.concat([h - lo, (h - pc).abs(), (lo - pc).abs()], axis=1).max(axis=1)
    a14, a100 = tr.rolling(14).mean(), tr.rolling(100).mean()
    e9, e50 = c.ewm(span=9, adjust=False).mean(), c.ewm(span=50, adjust=False).mean()
    lo50, hi50 = lo.rolling(50).min(), h.rolling(50).max()
    at = lambda s: s.values[zk]
    a = at(a14)
    return dict(m_ema50=(at(c) - at(e50)) / a, m_slope=at(e9 - e9.shift(3)) / a, m_body=at((c - o).abs() / (h - lo).replace(0, np.nan)),
                m_range=at(h - lo) / a, m_pull=(at(c) - top) / a, m_run10=at(c - c.shift(10)) / a,
                m_pos50=at((c - lo50) / (hi50 - lo50).replace(0, np.nan)), m_comp=a / at(a100), m_stop_atr=(top - stop) / a,
                m_since=np.r_[np.nan, np.diff(zk)].astype(float), m_zones50=(np.arange(len(zk)) - np.searchsorted(zk, zk - 50, side="right")).astype(float))


def hot(t: np.ndarray, ok: np.ndarray, r: np.ndarray, end: np.ndarray, n: int = HOT) -> np.ndarray:
    """Share of winners among the stream's last n stand-alone trades that had ended before each setup's time."""
    e = end[ok]; w = (r[ok] > 0).astype(float); order = np.argsort(e, kind="stable"); e, w = e[order], w[order]
    cum = np.r_[0.0, np.cumsum(w)]; j = np.searchsorted(e, t, side="left"); i = np.maximum(j - n, 0)
    return np.where(j >= 5, (cum[j] - cum[i]) / np.maximum(j - i, 1), np.nan)


def build(m1s: pd.DataFrame, tfs=TFS):
    import ea_order as EO, scalp14 as S
    from winner_anatomy import srv_to_utc
    for tf in ("5min", "15min", "30min"):
        EO.PARAMS.setdefault(tf, (20, 48))
    streams, rows = [], []
    for tf in tfs:
        x = m1s.resample(tf).agg(S.AGG).dropna(); step = pd.Timedelta(tf)
        for setup in B.SETUPS:
            for side in B.SIDES:
                d = EO.oriented(x, side); zk, top, stop = EO.zones(d, setup)
                if len(zk) == 0:
                    continue
                wait, hold = EO.PARAMS[tf]
                ok, xb, en, xp = B._alone(d.high.values, d.low.values, d.close.values, d.open.values, zk, top, stop, wait, hold, RR)
                safe = np.where(ok, en, 1.0); xs = np.where(ok, xp, 1.0)
                gross, risk = (xs - safe, safe - stop) if side == "long" else (1 / safe - 1 / xs, 1 / stop - 1 / safe)
                p = pd.DataFrame(dict(sid=len(streams), zi=np.arange(len(zk)), t=srv_to_utc(d.index[zk] + step), tf_min=step.total_seconds() / 60,
                                      setup=B.SETUPS.index(setup), side=1 if side == "long" else -1, stop_pct=(top - stop) / top,
                                      ok=ok, r=np.where(ok, (gross - B.COST) / risk, np.nan), end=srv_to_utc(d.index[xb] + step), **micro(d, zk, top, stop)))
                tt = p.t.values.astype("datetime64[ns]"); ee = p.end.values.astype("datetime64[ns]")
                good = ok & ~np.isnat(ee)
                p["hot20"] = hot(tt, good, p.r.values, ee)
                streams.append(dict(tf=tf, setup=setup, side=side, d=d, z=(zk, top, stop))); rows.append(p)
        print("built", tf, sum(len(r) for r in rows), flush=True)
    pool = pd.concat(rows, ignore_index=True)
    return streams, pool[pool.t.notna()].reset_index(drop=True)


def cross(pool: pd.DataFrame, root: str) -> pd.DataFrame:
    """Silver and currencies, read 2 hours late (guards a clock mismatch between vendors); stale values are dropped."""
    t = pd.DatetimeIndex(pool.t) - pd.Timedelta("2h"); X = pd.DataFrame(index=pool.index); s = {}
    for sym in ("xauusd", "xagusd", "eurusd", "usdjpy"):
        d = pd.read_parquet(f"{root}/{sym}/ticks.parquet", columns=["ts", "close"])
        x = pd.Series(d.close.values, index=pd.DatetimeIndex(d.ts).tz_localize(None)).sort_index()
        x = x[~x.index.duplicated()].resample("1h").last().dropna(); x.index = x.index + pd.Timedelta("1h"); s[sym] = x
    at = lambda x, back: x.reindex(t - pd.Timedelta(back), method="ffill", tolerance=pd.Timedelta("3D")).values
    X["x_silver24"] = at(s["xagusd"], "0h") / at(s["xagusd"], "24h") - 1
    gsr = (s["xauusd"] / s["xagusd"]).dropna(); X["x_gsr5d"] = at(gsr, "0h") / at(gsr, "120h") - 1
    for sym, nm in (("eurusd", "eur"), ("usdjpy", "jpy")):
        X[f"x_{nm}24"] = at(s[sym], "0h") / at(s[sym], "24h") - 1; X[f"x_{nm}5d"] = at(s[sym], "0h") / at(s[sym], "120h") - 1
    return X


def features(pool: pd.DataFrame, m1u: pd.DataFrame, root: str) -> pd.DataFrame:
    X = B.features(pool, m1u)
    for k in MICRO + ["hot20"]:
        X[k] = pool[k].values
    for k in ("ret_24h", "ret_5d", "ret_20d"):
        X[f"al_{k}"] = X[k].values * pool.side.values
    return pd.concat([X, cross(pool, root)], axis=1).replace([np.inf, -np.inf], np.nan)


def score(pool: pd.DataFrame, X: pd.DataFrame, shuffle: bool = False):
    from sklearn.ensemble import HistGradientBoostingClassifier
    ok = pool.ok.values & pool.end.notna().values; y = (pool.r.values > 0).astype(int); end = pool.end.values
    yr = pd.DatetimeIndex(pool.t).year.values; s = np.full(len(pool), np.nan); cut = {k: np.full(len(pool), np.nan) for k in PICKS}
    rng = np.random.default_rng(0); V = X.values
    for Y in range(B.FIRST_YEAR, int(yr.max()) + 1):
        tr = np.flatnonzero(ok & (end < np.datetime64(f"{Y}-01-01"))); te = yr == Y
        if te.sum() == 0 or len(tr) < 1000:
            continue
        if len(tr) > CAP:
            tr = np.sort(rng.choice(tr, CAP, replace=False))
        yt = rng.permutation(y[tr]) if shuffle else y[tr]
        m = HistGradientBoostingClassifier(max_iter=200, random_state=0).fit(V[tr], yt)
        ptr = m.predict_proba(V[tr])[:, 1]; s[te] = m.predict_proba(V[te])[:, 1]
        for k, q in PICKS.items():
            cut[k][te] = np.quantile(ptr, q)
        print("scored", Y, len(tr), flush=True)
    return s, cut


def passes(s: dict, base: dict) -> bool:
    return bool(B.passes(s, base) and (s.get("win") or 0) >= 0.60)


def bands(pool: pd.DataFrame, s: np.ndarray) -> list:
    """Stand-alone outcome of every scored, filled setup by score band (descriptive, not a trading rule)."""
    m = pool.ok.values & np.isfinite(s) & np.isfinite(pool.r.values); sc, r, tf = s[m], pool.r.values[m], pool.tf_min.values[m]
    rank = sc.argsort()[::-1]; out = []
    for name, f in (("top 0.5%", 0.005), ("top 1%", 0.01), ("top 2%", 0.02), ("top 5%", 0.05), ("top 10%", 0.10), ("all", 1.0)):
        i = rank[:max(1, int(len(rank) * f))]
        out.append(dict(band=name, setups=int(len(i)), win=round(float((r[i] > 0).mean()), 3), r=round(float(r[i].mean()), 3),
                        share_4h_plus=round(float((tf[i] >= 240).mean()), 3)))
    return out


def load(path):
    import scalp14 as S
    from winner_anatomy import utc_to_srv
    m1u = S.load_m1(path); m1s = m1u.copy(); m1s.index = utc_to_srv(m1s.index)
    return m1u, m1s[~m1s.index.duplicated()].sort_index()


def leak(path, root, tfs=("1h", "12h"), cut="2016-01-01", before="2015-12-01"):
    """Cross-check 1: inputs of early setups must not change when the data after `cut` is removed."""
    m1u, m1s = load(path); out = {}
    def feats(u, s):
        _, pool = build(s, tfs); X = features(pool, u, root); X["sid"] = pool.sid.values; X["t"] = pool.t.values
        return X[X.t < np.datetime64(before)].set_index(["sid", "t"])
    full = feats(m1u, m1s); part = feats(m1u[m1u.index < cut], m1s[m1s.index < utc_cut(cut)])
    both = full.index.intersection(part.index); a, b = full.loc[both], part.loc[both]
    bad = [c for c in a.columns if not np.allclose(a[c].values.astype(float), b[c].values.astype(float), rtol=1e-9, atol=1e-12, equal_nan=True)]
    out = dict(setups_compared=int(len(both)), setups_full=int(len(full)), setups_cut=int(len(part)), inputs=int(a.shape[1]), inputs_that_differ=bad)
    print("leak test", out, flush=True)
    return out


def utc_cut(cut):
    from winner_anatomy import utc_to_srv
    return utc_to_srv(pd.DatetimeIndex([cut]))[0]


def main(path, root, what="leak run"):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    if "leak" in what:
        res["leak_test"] = leak(path, root); OUT.write_text(json.dumps(res, indent=1))
    if "run" in what:
        m1u, m1s = load(path); streams, pool = build(m1s); X = features(pool, m1u, root)
        res["setups"] = int(len(pool)); res["inputs"] = list(X.columns)
        live = np.asarray(pd.DatetimeIndex(pool.t).year >= B.FIRST_YEAR)
        base = B.stats(B.simulate(streams, pool, live, RR)); res["no brain"] = base
        print("no brain", {k: v for k, v in base.items() if k != "by_tf"}, flush=True)
        s, cut = score(pool, X); res["bands"] = bands(pool, s)
        for b in res["bands"]:
            print(b, flush=True)
        for k in PICKS:
            t = B.simulate(streams, pool, live & (s >= cut[k]), RR); st = B.stats(t); st["pass"] = passes(st, base)
            if len(t):
                g = t.groupby(pd.DatetimeIndex(t.t_in).year).r
                st["by_year"] = {int(y): [int(n), round(float(w), 3), round(float(m), 3)] for y, n, w, m in zip(g.size().index, g.size(), g.apply(lambda v: (v > 0).mean()), g.mean())}
            res[k] = st; print(k, {a: v for a, v in st.items() if a != "by_year"}, flush=True)
            OUT.write_text(json.dumps(res, indent=1))
        s2, cut2 = score(pool, X, shuffle=True)
        sh = B.stats(B.simulate(streams, pool, live & (s2 >= cut2["B10"]), RR)); res["B10 shuffled labels"] = sh
        print("shuffled", {k: v for k, v in sh.items() if k != "by_tf"}, flush=True)
        OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], " ".join(a[2:]) or "leak run"))
