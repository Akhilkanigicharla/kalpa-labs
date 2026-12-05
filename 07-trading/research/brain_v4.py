"""A409: brain v4. (A) the A408 forecaster asked which of +1 / -1 ATR comes first, traded at 1R; (B) gold's drivers
(real yield, dollar, VIX) as a fixed rule and as learned inputs on the v3 benchmark trades.

Rules: research/validation/brain-v4-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_v4.py /tmp/mq/5m /tmp/gold_m1_stitched_srv.parquet /tmp/ctx
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v3 as V  # noqa: E402
import forecast_brain as F  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402

OUT = HERE.parent / "reports" / "brain-v4-2026-12-05.json"
BARS, TOP = 12, 0.90
DRIVERS = ["ry20", "ry5", "usd20", "vix", "vix5"]
LAG = dict(DFII10=1, VIXCLS=1, DTWEXBGS=5)                 # business days before a value may be used


@njit(cache=True)
def first_barrier(h, l, c, a, bars):
    """1 = +1 ATR reached first within `bars`, 0 = -1 ATR first, NaN = neither, or both inside one bar."""
    n = len(c); y = np.full(n, np.nan)
    for k in range(n - bars):
        if not a[k] > 0:
            continue
        up = c[k] + a[k]; dn = c[k] - a[k]
        for j in range(k + 1, k + bars + 1):
            hu = h[j] >= up; hd = l[j] <= dn
            if hu and hd:
                break
            if hu:
                y[k] = 1.0; break
            if hd:
                y[k] = 0.0; break
    return y


def barrier_rule(m5, b, p, a, step) -> pd.DataFrame:
    conf = pd.Series(np.abs(p - 0.5)); thr = conf.expanding(min_periods=2000).quantile(TOP).shift(1).values
    go = (conf.values > thr) & ~np.isnan(p) & (a > 0) & (p != 0.5); st = pd.Timedelta(step); end = b.index[go] + st
    return N._sig(N._at(m5, end), np.where(p[go] > 0.5, 1, -1), N._at(m5, end + BARS * st), stop_dist=a[go], tgt_r=1.0)


def part_a(folder) -> dict:
    m5 = F.load5(folder); gs, ge = L.gates(m5, extended=True); closed = N.closed_mask(m5, gs, ge); ev = F.events_srv(m5.index[0], m5.index[-1]); h4t, h4s = S.h4_state(m5)
    weeks = (m5.index[-1] - pd.Timestamp(f"{F.FIRST_YEAR}-01-01")).days / 7; res = {}
    for tf in F.TFS:
        b = m5 if tf == "5min" else m5.resample(tf).agg({**N.AGG, "volume": "sum"}).dropna(subset=["close"]); X = F.inputs(b, tf, ev, h4t, h4s)
        c = b.close.values; pc = b.close.shift(1); a = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean().values
        end = (b.index + pd.Timedelta(tf)).values; y = first_barrier(b.high.values, b.low.values, c, np.nan_to_num(a), BARS)
        known = np.empty(len(c), dtype="datetime64[ns]"); known[:len(c) - BARS] = end[BARS:]; known[len(c) - BARS:] = np.datetime64("2262-01-01"); out = {}
        for name, shuffle in (("model", False), ("control", True)):
            p = F.walk_forward(X, c, end, shuffle, y, known); dec = ~np.isnan(p) & ~np.isnan(y); conf = np.abs(p - 0.5); top = dec & (conf >= np.nanquantile(conf[dec], TOP))
            acc = dict(decided=int(dec.sum()), right=round(float(((p[dec] > 0.5) == (y[dec] > 0.5)).mean()), 4), up_first_share=round(float(y[dec].mean()), 4),
                       right_top10=round(float(((p[top] > 0.5) == (y[top] > 0.5)).mean()), 4), decided_share=round(float((~np.isnan(y)).mean()), 3))
            sig = barrier_rule(m5, b, p, np.nan_to_num(a), tf); t = N.trades(m5, closed, sig, N.SPREAD); s = N.stats(t, weeks)
            s["r_stress"] = N.stats(N.trades(m5, closed, sig, N.STRESS), weeks)["r"]; s["pass"] = N.passes(s); out[name] = dict(accuracy=acc, rule=s)
            print(tf, name, acc); print(tf, name, "rule", s, flush=True)
        out["passes"] = bool(out["model"]["rule"]["pass"] and not out["control"]["rule"]["pass"]); res[tf] = out
    return res


def drivers(folder: str) -> pd.DataFrame:
    """Daily driver table indexed by business day; each row holds only values already published on that day."""
    def load(name):
        d = pd.read_csv(f"{folder}/{name}.csv"); s = pd.to_numeric(d[name], errors="coerce"); s.index = pd.to_datetime(d.observation_date)
        return s.dropna().asfreq("B").ffill()
    ry, usd, vix = load("DFII10"), load("DTWEXBGS"), load("VIXCLS")
    x = pd.DataFrame(dict(ry20=(ry - ry.shift(20)).shift(LAG["DFII10"]), ry5=(ry - ry.shift(5)).shift(LAG["DFII10"]), usd20=(usd - usd.shift(20)).shift(LAG["DTWEXBGS"]),
                          vix=vix.shift(LAG["VIXCLS"]), vix5=(vix - vix.shift(5)).shift(LAG["VIXCLS"])))
    return x.ffill()


def at_entry(d: pd.DataFrame, t_in) -> pd.DataFrame:
    k = np.searchsorted(d.index.values, pd.DatetimeIndex(t_in).normalize().values, "right") - 1
    return pd.DataFrame(d.values[np.maximum(k, 0)], columns=d.columns).where(pd.Series(k >= 0), np.nan)


def fixed_rule(u: pd.DataFrame, g: pd.DataFrame) -> np.ndarray:
    """Buy kept when the real yield or the dollar fell over 20 days; sell kept when one of them rose."""
    buy = u.side.values > 0
    return np.where(buy, (g.ry20.values < 0) | (g.usd20.values < 0), (g.ry20.values > 0) | (g.usd20.values > 0))


def halves(u, keep, has) -> dict:
    r = u.r.values; t = u.t_in.values; mid = np.sort(t[has])[has.sum() // 2]; f = lambda mk: round(float(r[mk].mean()), 3) if mk.any() else None
    h1 = has & (t < mid); h2 = has & (t >= mid); rec = has & (t >= np.datetime64(N.RECENT)); k = keep & has
    d = dict(trades=int(has.sum()), kept=int(k.sum()), all_r=f(has), kept_r=f(k), skipped_r=f(has & ~keep), h1=dict(all=f(h1), kept=f(h1 & k)), h2=dict(all=f(h2), kept=f(h2 & k)),
             last_two_years=dict(all=f(rec), kept=f(rec & k)), split=str(pd.Timestamp(mid).date()))
    d["skill"] = bool(d["h1"]["kept"] - d["h1"]["all"] >= V.EDGE and d["h2"]["kept"] - d["h2"]["all"] >= V.EDGE)
    return d


def part_b(m1_path, ctx) -> dict:
    m = L.load(m1_path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); u = V.universe(m, closed); g = at_entry(drivers(ctx), u.t_in)
    has = ~g[["ry20", "usd20"]].isna().any(axis=1).values; res = dict(fixed_rule=halves(u, fixed_rule(u, g), has)); print("B1", res["fixed_rule"], flush=True)
    X = pd.concat([V.inputs(m, u), g[DRIVERS]], axis=1); scored, keep = V.walk_forward(u, X); _, ks = V.walk_forward(u, X, shuffle=True)
    res["learned"] = V.skill(u, scored, keep, ks); res["learned"]["inputs"] = int(X.shape[1]); print("B2", res["learned"], flush=True)
    if res["fixed_rule"]["skill"]:
        res["e8_fixed_rule_0.50%"] = V.e8(u[fixed_rule(u, g) | ~has], 0.50); res["summary_fixed_rule"] = V.summary(u[fixed_rule(u, g) | ~has]); print("E8", res["e8_fixed_rule_0.50%"])
    if res["learned"]["skill"]:
        res["e8_learned_0.50%"] = V.e8(u[~scored | keep], 0.50); res["summary_learned"] = V.summary(u[~scored | keep]); print("E8", res["e8_learned_0.50%"])
    return res


def main(folder5, m1_path, ctx):
    res = dict(part_a=part_a(folder5)); res["part_b"] = part_b(m1_path, ctx)
    res["anything_passed"] = bool(any(v["passes"] for v in res["part_a"].values()) or res["part_b"]["fixed_rule"]["skill"] or res["part_b"]["learned"]["skill"])
    print("anything passed:", res["anything_passed"]); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
