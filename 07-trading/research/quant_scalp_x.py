"""A379: quantitative scalping + intraday gold, cross-asset lead-lag and a walk-forward ML model.

Pass rules: research/validation/quant-scalp-crossasset-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/quant_scalp_x.py /tmp/hx /path/xauusd_M1.parquet [S ML W]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "reports" / "quant-scalp-crossasset-2026-12-05.json"
COST, SPLIT, DAY = 0.40, np.datetime64("2018-01-01"), 288
MIN = np.timedelta64(1, "m")


def load(root, sym):
    d = pd.read_parquet(f"{root}/{sym}/ticks.parquet", columns=["ts", "open", "close"])
    d["ts"] = d.ts.dt.tz_localize(None).astype("datetime64[ns]")
    return d[d.ts >= "2009-03-15"].drop_duplicates("ts").set_index("ts").sort_index()


def grid(m1: dict) -> pd.DataFrame:
    """5-minute closes of every symbol on gold's grid; a return exists only between two bars 5 minutes apart."""
    c = {s: d.close.resample("5min").last().dropna() for s, d in m1.items()}
    g = pd.DataFrame(index=c["xauusd"].index)
    step = np.r_[False, np.diff(g.index.values) == np.timedelta64(5, "m")]
    for s, x in c.items():
        lr = np.log(x.reindex(g.index)).diff().where(step)
        g[f"r_{s}"] = lr
        g[f"sd_{s}"] = lr.rolling(DAY, min_periods=200).std().shift(1)
    g["r_usd"] = (g.r_usdjpy - g.r_eurusd) / 2
    g["sd_usd"] = g.r_usd.rolling(DAY, min_periods=200).std().shift(1)
    for s in ("xauusd", "xagusd", "usd"):
        g[f"z_{s}"] = g[f"r_{s}"] / g[f"sd_{s}"]
    return g


def signals(g: pd.DataFrame, name: str, placebo: bool = False) -> np.ndarray:
    """+1 buy gold, -1 sell gold, 0 nothing, per 5-minute bar. Placebo = leader shifted by one day of bars."""
    lead = (lambda x: x.shift(DAY)) if placebo else (lambda x: x)
    zg, zs, zu = g.z_xauusd, lead(g.z_xagusd), lead(g.z_usd)
    if name == "S1":
        up, dn = (zs >= 2) & (zg < 1), (zs <= -2) & (zg > -1)
    elif name == "S2":
        up, dn = (zu <= -2) & (zg < 1), (zu >= 2) & (zg > -1)
    elif name == "S3":
        up, dn = (zs >= 1.5) & (zu <= -1.5) & (zg < 1), (zs <= -1.5) & (zu >= 1.5) & (zg > -1)
    elif name == "S4":
        z = lead(zg); up, dn = z >= 2, z <= -2
    else:
        raise ValueError(name)
    return (up.astype(int) - dn.astype(int)).values


def fills(bar_start: np.ndarray, gts: np.ndarray, hold: int):
    """Index of the gold minute bar to enter at (first bar at or after the 5-minute close) and to exit at."""
    t_in = bar_start + 5 * MIN
    e = np.searchsorted(gts, t_in)
    ok = (e < len(gts) - 1)
    e = np.minimum(e, len(gts) - 1)
    ok &= (gts[e] - t_in) <= 2 * MIN
    x = np.minimum(np.searchsorted(gts, gts[e] + hold * MIN), len(gts) - 1)
    return e, x, ok


def trade(sig: np.ndarray, bar_start: np.ndarray, gts: np.ndarray, gopen: np.ndarray, hold: int) -> pd.DataFrame:
    """One position at a time; no entries in the daily break hours (see section 0)."""
    e, x, ok = fills(bar_start, gts, hold)
    hr = (bar_start + 5 * MIN).astype("datetime64[h]").astype(int) % 24
    ok &= ~np.isin(hr, (20, 21, 22) if hold >= 60 else (21, 22)) & (sig != 0)
    rows, free = [], -1
    for i in np.flatnonzero(ok):
        if e[i] < free:
            continue
        rows.append((gts[e[i]], sig[i], sig[i] * (gopen[x[i]] - gopen[e[i]])))
        free = x[i]
    return pd.DataFrame(rows, columns=["t", "side", "gross"])


def stats(t: pd.DataFrame, days: pd.DatetimeIndex, cost: float = COST) -> dict:
    if len(t) == 0:
        return dict(trades=0)
    net = t.gross - cost
    h1, h2 = net[t.t.values < SPLIT], net[t.t.values >= SPLIT]
    daily = net.groupby(t.t.dt.normalize()).sum().reindex(days, fill_value=0.0)
    sharpe = float(daily.mean() / daily.std() * np.sqrt(252)) if daily.std() > 0 else 0.0
    return dict(trades=int(len(t)), per_year=round(len(t) / max(1, len(days) / 252), 0), win_rate=round(float((net > 0).mean()), 3),
                gross=round(float(t.gross.mean()), 3), net=round(float(net.mean()), 3),
                net_h1=round(float(h1.mean()), 3) if len(h1) else None, net_h2=round(float(h2.mean()), 3) if len(h2) else None,
                net_2x=round(float((t.gross - 2 * cost).mean()), 3), sharpe=round(sharpe, 2), total=round(float(net.sum()), 0))


def passes(s: dict) -> bool:
    return bool(s.get("trades", 0) >= 500 and (s.get("net") or -9) >= 0.10 and (s.get("net_h1") or -9) > 0
                and (s.get("net_h2") or -9) > 0 and (s.get("net_2x") or -9) > 0 and (s.get("sharpe") or -9) >= 0.5)


def passes_w(s: dict) -> bool:
    return bool(s.get("trades", 0) >= 300 and (s.get("r_h1") or -9) >= 0.05 and (s.get("r_h2") or -9) >= 0.05 and (s.get("r_2x") or -9) > 0)


def features(g: pd.DataFrame) -> pd.DataFrame:
    f = pd.DataFrame(index=g.index)
    for s in ("xauusd", "xagusd", "eurusd", "usdjpy"):
        r, sd = g[f"r_{s}"], g[f"sd_{s}"]
        for n in (1, 3, 12):
            f[f"{s}_{n}"] = r.rolling(n).sum() / (sd * np.sqrt(n))
    f["vol"] = np.log(g.sd_xauusd); f["hour"] = g.index.hour
    return f


def ml(g, gts, gopen, days):
    from sklearn.ensemble import HistGradientBoostingRegressor
    f = features(g); bar_start = g.index.values
    e, x, ok = fills(bar_start, gts, 15)
    y = (gopen[x] - gopen[e]) / (gopen[e] * g.sd_xauusd.values * np.sqrt(3))
    ok &= f.notna().all(axis=1).values & np.isfinite(y)
    yr = g.index.year.values; sig = np.zeros(len(g), dtype=int)
    for Y in range(2013, int(yr.max()) + 1):
        tr, te = ok & (yr < Y), ok & (yr == Y)
        if te.sum() == 0:
            continue
        m = HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(f.values[tr], y[tr])
        thr = np.quantile(np.abs(m.predict(f.values[tr])), 0.95)
        p = m.predict(f.values[te])
        sig[np.flatnonzero(te)] = np.where(p >= thr, 1, np.where(p <= -thr, -1, 0))
        print("ML", Y, "train", int(tr.sum()), "signals", int((np.abs(p) >= thr).sum()), flush=True)
    t = trade(sig, bar_start, gts, gopen, 15)
    return stats(t, days[days >= "2013-01-01"])


def swing(path):
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
    import ea_order as EO, scalp14 as S
    from winner_anatomy import utc_to_srv
    m1 = S.load_m1(path); m1.index = utc_to_srv(m1.index)                 # broker server time, as in A376
    x = m1[~m1.index.duplicated()].sort_index().resample("12h").agg(S.AGG).dropna()
    d = EO.oriented(x, "long"); z = EO.zones(d, "fresh_v"); out = {}
    for rr in (2.0, 1.5, 1.0):
        t, t2 = EO.run(d, z, "12h", "long", COST, rr=rr), EO.run(d, z, "12h", "long", 2 * COST, rr=rr)
        h = pd.DatetimeIndex(t.t_in).values < SPLIT
        out[f"fresh_v long 12h target {rr}R"] = dict(trades=int(len(t)), win_rate=round(float((t.r > 0).mean()), 3), r=round(float(t.r.mean()), 3),
                                                     r_h1=round(float(t.r[h].mean()), 3), r_h2=round(float(t.r[~h].mean()), 3),
                                                     r_2x=round(float(t2.r.mean()), 3), total_r=round(float(t.r.sum()), 1))
        out[f"fresh_v long 12h target {rr}R"]["pass"] = passes_w(out[f"fresh_v long 12h target {rr}R"])
    return out


def main(root, gold_path=None, what="S ML W"):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    if "S" in what or "ML" in what:
        m1 = {s: load(root, s) for s in ("xauusd", "xagusd", "eurusd", "usdjpy")}
        g = grid(m1); gts, gopen = m1["xauusd"].index.values, m1["xauusd"].open.values
        days = pd.bdate_range(g.index[0].normalize(), g.index[-1].normalize())
    if "S" in what:
        for name in ("S1", "S2", "S3", "S4"):
            for hold in (15, 60):
                s = stats(trade(signals(g, name), g.index.values, gts, gopen, hold), days)
                pl = stats(trade(signals(g, name, placebo=True), g.index.values, gts, gopen, hold), days)
                s["placebo_gross"] = pl.get("gross"); s["pass"] = passes(s)
                res[f"{name} hold {hold}m"] = s; print(name, hold, s, flush=True)
    if "ML" in what:
        s = ml(g, gts, gopen, days); s["pass"] = passes(s); res["S5 ML hold 15m"] = s; print("S5", s, flush=True)
    if "W" in what and gold_path:
        w = swing(gold_path); res.update(w)
        for k, v in w.items():
            print(k, v, flush=True)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1] if len(a) > 1 else None, " ".join(a[2:]) or "S ML W"))
