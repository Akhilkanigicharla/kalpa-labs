"""A360: test the Drive-folder ideas on the final E8 bot. Pass rule and pre-registered rules:
research/validation/drive-ideas-test-2026-12-03.md (written before this ran). Research only, not investment advice.
Usage (from 07-trading):  python3 research/validation/drive_ideas_run.py two_year | long | all"""
import json, sys, pathlib, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent))
MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
sys.argv = [sys.argv[0], "10000"]
import numpy as np, pandas as pd
from scipy import stats as sst
import derisk_windows as D
import drive_ideas as DI
V = D.V; b, em, S, E = V.b, V.em, V.S, V.E
START = 10_000.0
OUT = HERE.parent.parent / "reports" / "drive-ideas-test-2026-12-03.json"
RES = json.loads(OUT.read_text()) if OUT.exists() else {}

_stop_dist = em.stop_dist
def _sd(strategy, row, atr_by_tf):               # the sweep strategy carries its real stop distance
    return float(row.dist) if strategy.startswith("SWEEP") else _stop_dist(strategy, row, atr_by_tf)
em.stop_dist = _sd

TRAIL = None                                     # set per build: None = baseline exits
def _msnr_trades(x, tf, setup, side, rand_seed=None):
    real = b.g.clean(x); df = b.mirror(real) if side == "short" else real
    zs = b.mr.filt(b.SETUPS[setup](df, k=2, storyline_on=False), real, df, True, side)
    w, h = {"1h": (20, 48), "2h": (10, 24), "4h": (10, 20)}[tf]
    t = DI.simulate_trail(df, zs, wait=w, hold=h, rr=2.0, cost=b.MSNR_COST / float(real.close.mean()), trail=TRAIL)
    if t.empty:
        return pd.DataFrame(columns=["t_in", "t_out", "side", "r"])
    return pd.DataFrame(dict(t_in=df.index[t.entry_bar.values], t_out=df.index[t.exit_bar.values],
                             side=1 if side == "long" else -1, r=t.r.values))
_ORIG_MSNR = b.msnr_trades
b.msnr_trades = _msnr_trades


def build(fr, trail=None, cost_mult=1.0):
    global TRAIL
    TRAIL = trail
    b.MSNR_COST = 0.40 * cost_mult; em.e.COST = 0.40 * cost_mult
    t = V.trades(fr)
    b.MSNR_COST = 0.40; em.e.COST = 0.40
    return t.assign(dist=np.nan)


def kw_for(news, cost_mult=1.0):
    w = dict(em.WEIGHTS_2026_11_21, **{"SWEEP2 1h": 0.5})
    return dict(V.KW, mix_risk=0.003, gap_budget=0.015, derisk_at=news, weights=w, extra_cost=0.30 * cost_mult)


def metrics(t, fr, kw, mid):
    p, mt, ck = S.run(t, fr, kw)
    d = S.daily_table(ck)
    eq = ck["eq"].values; peak = np.maximum.accumulate(np.r_[START, eq])[1:]
    tc = pd.to_datetime(p.t_close)
    a = E.sim(d); pas = a[a.result == "pass"]; fin = a[a.result != "open"]
    sr = float(d.pnl.mean() / d.pnl.std()) if d.pnl.std() > 0 else 0.0
    return dict(trades=int(len(p)), net=round(float(p.pnl.sum())), win_pct=round(float((p.r_real > 0.05).mean() * 100), 1),
                worst_day=round(float(d.low.min())), worst_drop=round(float((peak - eq).max())),
                is_net=round(float(p.pnl[tc < mid].sum())), oos_net=round(float(p.pnl[tc >= mid].sum())),
                pass_pct=round(len(pas) / max(len(fin), 1) * 100, 1), sr_daily=round(sr, 4),
                _daily=d.pnl.round(2).tolist())


def variant_trades(name, base, fr, trail_t, sweep_p=None, gate_p=None, cost_mult=1.0, trail_built=None):
    parts = set(name.split("+"))
    t = trail_built if "T" in parts else base
    if "S" in parts:
        t = pd.concat([t, DI.sweep_trades(fr["1h"], fr["4h"], 0.40 * cost_mult, sweep_p)], ignore_index=True)
    if "G" in parts:
        t = DI.regime_gate(t, fr["4h"], gate_p)
    return t


NAMES = ["T", "G", "S", "T+G", "T+S", "G+S", "T+G+S"]


def two_year():
    fr = b.frames(); win, ev = D.windows(fr["1h"])
    news = {w for w in win if not (w.hour in (20, 21) and w.dayofweek <= 3) or any(abs((w - e).total_seconds()) <= 3 * 3600 for e in ev)}
    h1 = fr["1h"]; mid = h1.index[0] + (h1.index[-1] - h1.index[0]) / 2
    RES["meta"] = dict(data=f"GC=F 1h {h1.index[0]} to {h1.index[-1]}", oos_split=str(mid), engine="final_e8 kwargs")
    # sanity: the rewritten simulator reproduces the baseline trades exactly
    global TRAIL
    b.msnr_trades = _ORIG_MSNR; ref = V.trades(fr); b.msnr_trades = _msnr_trades
    base = build(fr)
    same = len(ref) == len(base) and np.allclose(ref.r.values, base.r.values) and (ref.t_out.values == base.t_out.values).all()
    RES["meta"]["simulator_matches_baseline"] = bool(same)
    print("simulator identical:", same, flush=True)
    for cm, tag in ((1.0, ""), (2.0, "_2x")):
        kw = kw_for(news, cm)
        base_c = base if cm == 1 else build(fr, cost_mult=cm)
        tr_c = build(fr, DI.TRAIL_DEFAULT, cm)
        RES["base" + tag] = metrics(base_c, fr, kw, mid); print("base" + tag, {k: v for k, v in RES["base" + tag].items() if k[0] != "_"}, flush=True)
        for nm in NAMES:
            t = variant_trades(nm, base_c, fr, None, cost_mult=cm, trail_built=tr_c)
            RES[nm + tag] = metrics(t, fr, kw, mid)
            print(nm + tag, {k: v for k, v in RES[nm + tag].items() if k[0] != "_"}, flush=True)
        OUT.write_text(json.dumps(RES, indent=1, default=str))
    # nearby +-25% on each single idea's thresholds (and on combos built from them)
    kw = kw_for(news)
    near = {"T": [("body", 0.6), ("body", 1.0), ("rng_atr", 0.75), ("rng_atr", 1.25), ("prog", 0.6), ("prog", 1.0),
                  ("mult", 0.75), ("mult", 1.25)],
            "G": [("min_score", 2), ("min_score", 4), ("slope", 0.01875), ("slope", 0.03125), ("atr_ratio", 0.825),
                  ("atr_ratio", 1.375), ("band", 0.28125), ("band", 0.46875)],
            "S": [("k", 4), ("k", 6), ("stop_atr", 1.125), ("stop_atr", 1.875), ("min_rr", 1.125), ("min_rr", 1.875),
                  ("rej", 0.375), ("rej", 0.625)]}
    RES["nearby"] = {}
    for idea, lst in near.items():
        for key, val in lst:
            nm = f"{idea} {key}={val}"
            if idea == "T":
                t = build(fr, dict(DI.TRAIL_DEFAULT, **{key: val}))
            elif idea == "G":
                t = DI.regime_gate(base, fr["4h"], {key: val})
            else:
                t = pd.concat([base, DI.sweep_trades(fr["1h"], fr["4h"], 0.40, {key: val})], ignore_index=True)
            m = metrics(t, fr, kw, mid); m.pop("_daily")
            RES["nearby"][nm] = m; print("nearby", nm, m, flush=True)
            OUT.write_text(json.dumps(RES, indent=1, default=str))


def long_run():
    import btc_test as T
    import long_history_test as L
    h = L.gold(); cost = 0.40 / float(h.close.tail(5000).mean())
    global TRAIL
    out = {}
    for nm in ["base", "T"]:
        TRAIL = DI.TRAIL_DEFAULT if nm == "T" else None
        t0 = time.time(); t, fr = T.trades(h, cost); print(nm, "built", len(t), round(time.time() - t0), "s", flush=True)
        out[nm] = t
    TRAIL = None
    mean = float(h.close.mean())
    sw = DI.sweep_trades(fr["1h"], fr["4h"], cost * mean).assign(w=0.5)
    res = {}
    for nm in ["base"] + NAMES:
        parts = set(nm.split("+"))
        t = out["T"] if "T" in parts else out["base"]
        if "S" in parts:
            t = pd.concat([t, sw], ignore_index=True)
        if "G" in parts:
            t = DI.regime_gate(t, fr["4h"])
        t = t.copy(); t["usd"] = t.r * t.w * T.RISK * START; t["y"] = pd.to_datetime(t.t_out).dt.year
        yr = t.groupby("y").usd.sum()
        eq = START + t.sort_values("t_out").usd.cumsum()
        res[nm] = dict(trades=len(t), win_pct=round(float((t.r > 0.05).mean() * 100), 1), profit=round(float(t.usd.sum())),
                       worst_drop=round(float((eq - eq.cummax()).min())),
                       worst_day=round(float(t.groupby(pd.to_datetime(t.t_out).dt.date).usd.sum().min())),
                       years={int(k): round(float(v)) for k, v in yr.items()})
    by = res["base"]["years"]
    for nm in NAMES:
        y = res[nm]["years"]; ys = sorted(set(by) | set(y))
        worse = sum(y.get(k, 0) < by.get(k, 0) for k in ys)
        res[nm]["years_worse"] = f"{worse}/{len(ys)}"; res[nm]["years_positive"] = f"{sum(y.get(k, 0) > 0 for k in ys)}/{len(ys)}"
        print(nm, {k: v for k, v in res[nm].items() if k != "years"}, flush=True)
    res["base"]["years_positive"] = f"{sum(v > 0 for v in by.values())}/{len(by)}"
    res["meta"] = dict(data=f"XAU/USD 1h {h.index[0]} to {h.index[-1]}", harness="btc_test.trades + 0.30% risk x weight, R-based")
    RES.update(json.loads(OUT.read_text()) if OUT.exists() else {})   # the 2-year run may have written meanwhile
    RES["long21y"] = res
    (OUT.parent / "drive-ideas-long21y.tmp.json").write_text(json.dumps(res, default=str))
    OUT.write_text(json.dumps(RES, indent=1, default=str))


def dsr(dr, n_trials, var_sr):
    dr = np.asarray(dr); sr = dr.mean() / dr.std(); T_ = len(dr)
    g3, g4 = sst.skew(dr), sst.kurtosis(dr, fisher=False); em_ = 0.5772156649
    sr0 = np.sqrt(var_sr) * ((1 - em_) * sst.norm.ppf(1 - 1 / n_trials) + em_ * sst.norm.ppf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(T_ - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return dict(sr_ann=round(float(sr * np.sqrt(252)), 2), sr0_ann=round(float(sr0 * np.sqrt(252)), 2),
                dsr=round(float(sst.norm.cdf(z)), 3))


def verdict():
    tmp = OUT.parent / "drive-ideas-long21y.tmp.json"
    if tmp.exists():
        RES["long21y"] = json.loads(tmp.read_text()); tmp.unlink()
    base, b2, L = RES["base"], RES["base_2x"], RES.get("long21y", {})
    rows = {}
    for nm in NAMES:
        v, v2 = RES[nm], RES[nm + "_2x"]
        a = (v["oos_net"] > base["oos_net"] and abs(v["worst_day"]) <= 1.1 * abs(base["worst_day"])
             and v["worst_drop"] <= 1.1 * base["worst_drop"])
        bb = v2["net"] > b2["net"]
        c = None
        if nm in L:
            w, n = map(int, L[nm]["years_worse"].split("/")); c = w <= n / 3
        ideas = set(nm.split("+"))
        nb = [m["net"] > base["net"] for k, m in RES.get("nearby", {}).items() if k.split()[0] in ideas]
        d = all(nb) if nb else None
        rows[nm] = dict(a_oos_and_risk=a, b_2x_cost=bb, c_21y_years=c, d_nearby=d, keep=bool(a and bb and c and d))
    # multiple testing: every main + nearby run at 1x cost on the 2-year data
    srs = [RES[k]["sr_daily"] for k in ["base"] + NAMES] + [m["sr_daily"] for m in RES.get("nearby", {}).values()]
    best = max(NAMES, key=lambda k: RES[k]["sr_daily"])
    RES["multiple_testing"] = dict(trials=len(srs) - 1, best=best,
                                   best_dsr=dsr(RES[best]["_daily"], len(srs) - 1, float(np.var(srs, ddof=1))),
                                   base_dsr=dsr(RES["base"]["_daily"], len(srs) - 1, float(np.var(srs, ddof=1))))
    RES["verdict"] = rows
    print(json.dumps(rows, indent=0), RES["multiple_testing"], flush=True)
    OUT.write_text(json.dumps(RES, indent=1, default=str))


def diag():
    """Post-hoc diagnostic (added AFTER seeing that the 2x-cost baseline hits the $9,300 floor): same 2x costs with
    the floor off, so the trail's 2x-cost gain can be told apart from floor path luck. Not part of the pass rule."""
    fr = b.frames(); win, ev = D.windows(fr["1h"])
    news = {w for w in win if not (w.hour in (20, 21) and w.dayofweek <= 3) or any(abs((w - e).total_seconds()) <= 3 * 3600 for e in ev)}
    h1 = fr["1h"]; mid = h1.index[0] + (h1.index[-1] - h1.index[0]) / 2
    kw = dict(kw_for(news, 2.0), eq_floor=None)
    out = {}
    for nm, tr in (("base", None), ("T", DI.TRAIL_DEFAULT)):
        m = metrics(build(fr, tr, 2.0), fr, kw, mid); m.pop("_daily"); out[nm] = m; print(nm, m, flush=True)
    cur = json.loads(OUT.read_text()); cur["diag_2x_no_floor"] = out; OUT.write_text(json.dumps(cur, indent=1, default=str))


if __name__ == "__main__":
    if MODE == "diag":
        diag()
    if MODE in ("two_year", "all"):
        two_year()
    if MODE in ("long", "all"):
        long_run()
    if MODE in ("verdict", "all"):
        verdict()
