"""A381: a quant brain that picks which setups to trade (walk-forward setup picker over 36 strategy streams).

Pass rules: research/validation/quant-brain-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/quant_brain.py /path/xauusd_M1.parquet
Needs /tmp/ctx (FRED csv + gpr.xls) and the events csv, as research/scalp15.py. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
OUT = HERE.parent / "reports" / "quant-brain-2026-12-05.json"
TFS = ("15min", "30min", "1h", "2h", "4h", "6h", "8h", "12h", "1D")
SETUPS, SIDES, TARGETS = ("fresh_v", "qm"), ("long", "short"), (2.0, 1.0)
PICKS = {"B30": 0.70, "B10": 0.90}
COST, FIRST_YEAR, SPLIT = 0.40, 2013, pd.Timestamp("2019-07-01")
EVENTS, CTX = "/tmp/hfdata/data/events/high_impact_events.csv", "/tmp/ctx"


@njit(cache=True)
def _alone(h, lo, c, o, zk, ztop, zstop, wait, hold, rr):
    """Every zone traded on its own (no 'busy' rule): the label the brain learns from. Same fills as ea_order._sim_ea."""
    n = len(h); nz = len(zk)
    ok = np.zeros(nz, np.bool_); xb = np.zeros(nz, np.int64); en = np.zeros(nz); xp = np.zeros(nz)
    for z in range(nz):
        ka = zk[z]; top = ztop[z]; stop = zstop[z]
        if top - stop <= 0 or top <= 0:
            continue
        e = -1; px = 0.0
        for i in range(ka + 1, min(ka + wait, n - 1) + 1):
            if lo[i] <= top:
                e = i; px = min(top, o[i])
                break
        if e < 0 or px <= stop:
            continue
        target = px + rr * (px - stop); end = min(e + hold, n); ex = end - 1; exit_px = c[ex]
        for i in range(e, end):
            if lo[i] <= stop:
                exit_px = min(stop, o[i]) if i > e else stop
                ex = i
                break
            if (h[i] >= target and i > e) or (i == e and c[i] >= target):
                exit_px = max(target, o[i]) if i > e else target
                ex = i
                break
        ok[z] = True; xb[z] = ex; en[z] = px; xp[z] = exit_px
    return ok, xb, en, xp


def session(hour: np.ndarray) -> np.ndarray:
    """0 Asia (22-07 UTC), 1 London (07-13), 2 New York (13-22)."""
    return np.where((hour >= 7) & (hour < 13), 1, np.where((hour >= 13) & (hour < 22), 2, 0))


def build(m1s: pd.DataFrame):
    """All setups of all streams with their stand-alone outcome per target. m1s = gold M1 in server time."""
    import ea_order as EO, scalp14 as S
    from winner_anatomy import srv_to_utc
    for tf in ("15min", "30min"):
        EO.PARAMS.setdefault(tf, (20, 48))
    streams, rows = [], []
    for tf in TFS:
        x = m1s.resample(tf).agg(S.AGG).dropna(); step = pd.Timedelta(tf)
        for setup in SETUPS:
            for side in SIDES:
                d = EO.oriented(x, side); zk, top, stop = EO.zones(d, setup)
                if len(zk) == 0:
                    continue
                wait, hold = EO.PARAMS[tf]
                p = pd.DataFrame(dict(sid=len(streams), zi=np.arange(len(zk)), t=srv_to_utc(d.index[zk] + step),
                                      tf_min=step.total_seconds() / 60, setup=SETUPS.index(setup), side=1 if side == "long" else -1,
                                      stop_pct=(top - stop) / top))
                for rr in TARGETS:
                    ok, xb, en, xp = _alone(d.high.values, d.low.values, d.close.values, d.open.values, zk, top, stop, wait, hold, rr)
                    safe = np.where(ok, en, 1.0); xs = np.where(ok, xp, 1.0)
                    gross, risk = (xs - safe, safe - stop) if side == "long" else (1 / safe - 1 / xs, 1 / stop - 1 / safe)
                    p[f"ok_{rr}"] = ok; p[f"r_{rr}"] = np.where(ok, (gross - COST) / risk, np.nan)
                    p[f"end_{rr}"] = srv_to_utc(d.index[xb] + step)
                streams.append(dict(tf=tf, setup=setup, side=side, d=d, z=(zk, top, stop)))
                rows.append(p)
        print("built", tf, sum(len(r) for r in rows), flush=True)
    pool = pd.concat(rows, ignore_index=True)
    return streams, pool[pool.t.notna()].reset_index(drop=True)


def features(pool: pd.DataFrame, m1u: pd.DataFrame) -> pd.DataFrame:
    """Only what is known when the setup appears (m1u = gold M1 in UTC)."""
    import scalp14 as S
    t = pd.DatetimeIndex(pool.t); X = pool[["tf_min", "setup", "side", "stop_pct"]].copy()
    X["hour"] = t.hour; X["dow"] = t.dayofweek; X["session"] = session(t.hour.values)
    h1 = m1u.resample("1h").agg(S.AGG).dropna(); hc = h1.close.copy(); hc.index = hc.index + pd.Timedelta("1h")
    at = lambda s, when: s.reindex(when, method="ffill").values
    now = at(hc, t)
    X["ret_4h"] = now / at(hc, t - pd.Timedelta("4h")) - 1; X["ret_24h"] = now / at(hc, t - pd.Timedelta("24h")) - 1
    a = S.atr(h1); reg = a / a.rolling(500).median(); reg.index = reg.index + pd.Timedelta("1h"); X["atr_regime"] = at(reg, t)
    dc = m1u.close.resample("1D").last().dropna(); dc.index = dc.index + pd.Timedelta("1D")          # usable after the day ends
    for n in (5, 20, 60):
        X[f"ret_{n}d"] = at(dc.pct_change(n), t)
    X["vol_20d"] = at(dc.pct_change().rolling(20).std(), t); X["dist_60d_high"] = at(dc / dc.rolling(60).max() - 1, t)
    day = t.normalize()

    def fred(s):
        x = pd.read_csv(f"{CTX}/{s}.csv", na_values=".")
        return pd.Series(x.iloc[:, 1].astype(float).values, index=pd.to_datetime(x.iloc[:, 0])).dropna()
    lag = lambda s, d: s.reindex(day - pd.Timedelta(days=d), method="ffill").values
    vix, dx, ry, y10, ff = fred("VIXCLS"), fred("DTWEXBGS"), fred("DFII10"), fred("DGS10"), fred("DFF")
    X["vix"] = lag(vix, 1); X["vix_chg5"] = X.vix - lag(vix, 8)
    X["dxy_pct5"] = lag(dx, 2) / lag(dx, 9) - 1; X["dxy_pct20"] = lag(dx, 2) / lag(dx, 30) - 1
    X["realyld"] = lag(ry, 2); X["realyld_chg5"] = X.realyld - lag(ry, 9); X["realyld_chg20"] = X.realyld - lag(ry, 30)
    X["us10y_chg5"] = lag(y10, 2) - lag(y10, 9); X["fed"] = lag(ff, 2); X["fed_chg90"] = X.fed - lag(ff, 92)
    g = pd.read_excel(f"{CTX}/gpr.xls"); g = pd.Series(g.GPRD.values, index=pd.to_datetime(g.DAY.astype(str), format="%Y%m%d")).dropna()
    X["gpr"] = lag(g, 1); X["gpr_7_30"] = lag(g.rolling(7).mean() / g.rolling(30).mean(), 1)
    ev = pd.read_csv(EVENTS); ev["u"] = pd.to_datetime(ev.event_utc, utc=True).dt.tz_localize(None)
    for name, e in [("any", ev)] + [(k, ev[ev.event_type == k]) for k in sorted(ev.event_type.unique())]:
        u = np.sort(e.u.values.astype("datetime64[ns]")); k = np.searchsorted(u, t.values)
        X[f"min_to_{name}"] = np.where(k < len(u), (u[np.minimum(k, len(u) - 1)] - t.values) / np.timedelta64(1, "m"), 1e6)
        X[f"min_since_{name}"] = np.where(k > 0, (t.values - u[np.maximum(k - 1, 0)]) / np.timedelta64(1, "m"), 1e6)
    return X


def score(pool: pd.DataFrame, X: pd.DataFrame, rr: float, shuffle: bool = False):
    """Walk-forward scores and the training-year percentile cut-offs for every setup from FIRST_YEAR on."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    ok = pool[f"ok_{rr}"].values; y = (pool[f"r_{rr}"].values > 0).astype(int); end = pool[f"end_{rr}"].values
    yr = pd.DatetimeIndex(pool.t).year.values; s = np.full(len(pool), np.nan); cut = {k: np.full(len(pool), np.nan) for k in PICKS}
    rng = np.random.default_rng(0)
    for Y in range(FIRST_YEAR, int(yr.max()) + 1):
        tr = ok & (end < np.datetime64(f"{Y}-01-01")); te = yr == Y
        if te.sum() == 0 or tr.sum() < 1000:
            continue
        yt = rng.permutation(y[tr]) if shuffle else y[tr]
        m = HistGradientBoostingClassifier(max_iter=200, random_state=0).fit(X.values[tr], yt)
        ptr = m.predict_proba(X.values[tr])[:, 1]; s[te] = m.predict_proba(X.values[te])[:, 1]
        for k, q in PICKS.items():
            cut[k][te] = np.quantile(ptr, q)
    return s, cut


def stats(t: pd.DataFrame) -> dict:
    if len(t) == 0:
        return dict(trades=0)
    h = pd.DatetimeIndex(t.t_in) < SPLIT
    f = lambda x: round(float(x), 3) if len(t) else None
    return dict(trades=int(len(t)), win=f((t.r > 0).mean()), r=f(t.r.mean()), r_h1=f(t.r[h].mean()) if h.any() else None,
                r_h2=f(t.r[~h].mean()) if (~h).any() else None, r_2x=f(t.r2.mean()), total_r=round(float(t.r.sum()), 1),
                by_tf={k: int(v) for k, v in t.tf.value_counts().items()})


def simulate(streams, pool, mask, rr):
    """EA-order simulation of the chosen setups, stream by stream."""
    import ea_order as EO
    out = []
    for sid, st in enumerate(streams):
        zi = pool.zi.values[mask & (pool.sid.values == sid)]
        if len(zi) == 0:
            continue
        zk, top, stop = st["z"]
        t = EO.run(st["d"], (zk[zi], top[zi], stop[zi]), st["tf"], st["side"], COST, rr=rr)
        if len(t):
            t["tf"] = st["tf"]; out.append(t)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def passes(s: dict, base: dict) -> bool:
    return bool(s.get("trades", 0) >= 300 and (s.get("r_h1") or -9) >= 0.05 and (s.get("r_h2") or -9) >= 0.05 and (s.get("r_2x") or -9) > 0
                and s["r_h1"] > (base.get("r_h1") or 9) and s["r_h2"] > (base.get("r_h2") or 9))


def one_stream(path, tf="12h", setup="fresh_v", side="long"):
    """Addendum 0b: the same scores and B30 cut-off, applied to one stream only."""
    import scalp14 as S
    from winner_anatomy import utc_to_srv
    m1u = S.load_m1(path); m1s = m1u.copy(); m1s.index = utc_to_srv(m1s.index); m1s = m1s[~m1s.index.duplicated()].sort_index()
    streams, pool = build(m1s); X = features(pool, m1u); res = json.loads(OUT.read_text()) if OUT.exists() else {}
    sid = next(i for i, st in enumerate(streams) if (st["tf"], st["setup"], st["side"]) == (tf, setup, side))
    mine = np.asarray(pd.DatetimeIndex(pool.t).year >= FIRST_YEAR) & (pool.sid.values == sid)
    for rr in TARGETS:
        base = stats(simulate(streams, pool, mine, rr)); s, cut = score(pool, X, rr)
        st = stats(simulate(streams, pool, mine & (s >= cut["B30"]), rr))
        st["pass"] = bool(st.get("trades", 0) >= 200 and (st.get("r_h1") or -9) >= 0.05 and (st.get("r_h2") or -9) >= 0.05 and (st.get("r_2x") or -9) > 0
                          and st["r_h1"] > (base.get("r_h1") or 9) and st["r_h2"] > (base.get("r_h2") or 9))
        st["win60"] = bool((st.get("win") or 0) >= 0.60)
        for k, v in ((f"{rr}R {setup} {side} {tf} no brain", base), (f"{rr}R {setup} {side} {tf} B30", st)):
            v.pop("by_tf", None); res[k] = v; print(k, v, flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


def main(path):
    import scalp14 as S
    from winner_anatomy import utc_to_srv
    m1u = S.load_m1(path); m1s = m1u.copy(); m1s.index = utc_to_srv(m1s.index); m1s = m1s[~m1s.index.duplicated()].sort_index()
    streams, pool = build(m1s); X = features(pool, m1u); res = dict(setups=int(len(pool)), features=list(X.columns))
    live = np.asarray(pd.DatetimeIndex(pool.t).year >= FIRST_YEAR)
    for rr in TARGETS:
        base = stats(simulate(streams, pool, live, rr)); res[f"{rr}R no brain"] = base
        print(rr, "no brain", {k: v for k, v in base.items() if k != "by_tf"}, flush=True)
        s, cut = score(pool, X, rr)
        for k in PICKS:
            st = stats(simulate(streams, pool, live & (s >= cut[k]), rr)); st["pass"] = passes(st, base); st["win60"] = bool((st.get("win") or 0) >= 0.60)
            res[f"{rr}R {k}"] = st; print(rr, k, st, flush=True)
        s2, cut2 = score(pool, X, rr, shuffle=True)
        sh = stats(simulate(streams, pool, live & (s2 >= cut2["B30"]), rr)); res[f"{rr}R B30 shuffled labels"] = sh
        print(rr, "shuffled", {k: v for k, v in sh.items() if k != "by_tf"}, flush=True)
        OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(one_stream(sys.argv[1]) if len(sys.argv) > 2 and sys.argv[2] == "stream" else main(sys.argv[1]))
