"""A376: retest every gold-bot strategy in EA order and pick the sleeves the rebuilt EA will run.

Pass rules: research/validation/rebuild-ea-order-2026-12-05.md section 0 (committed before results).
Stages: N no-edge check of every simulator; S 34 sleeves on 2009-2026; H holdout 2004-2009; P portfolio.
Usage (from 07-trading): python3 research/rebuild.py /path/xauusd_M1.parquet [N S H P]
Research only, not investment advice."""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import best_combo_gold as b  # noqa: E402
import ea_design_gold as e  # noqa: E402
import ea_msnr_gold as m  # noqa: E402
import ea_order as EO  # noqa: E402
import gold_ema9_msnr as g  # noqa: E402
import long_history_test as L  # noqa: E402
import scalp14 as S  # noqa: E402
import tf_ladder as T  # noqa: E402
from winner_anatomy import utc_to_srv, dsr  # noqa: E402

COST = 0.40
SPLIT = pd.Timestamp("2018-01-01")
N_TRIALS = 145
TFS = ("1h", "2h", "4h", "6h", "8h", "12h", "1D")
EMA_HOLD = {"1h": 48, "2h": 24, "4h": 12, "12h": 12, "1D": 12}
LIVE_W = {"fresh_v long 1h": 1.0, "fresh_v long 2h": 1.0, "fresh_v short 2h": 1.0, "fresh_v long 4h": 0.5,
          "qm long 1h": 0.5, "qm long 4h": 0.5, "qm short 1h": 0.5, "EA+MSNR 1h": 0.5}
OUT = HERE.parent / "reports" / "rebuild-2026-12-05.json"
CACHE = Path("/tmp/rebuild_trades.pkl")


def save(res):
    OUT.write_text(json.dumps(res, indent=1, default=str))


def load_res():
    return json.loads(OUT.read_text()) if OUT.exists() else {}


def frames_from(h1_or_m1: pd.DataFrame):
    return {tf: h1_or_m1.resample(tf).agg(S.AGG).dropna() for tf in TFS}


# ----------------------------------------------------------------- sleeves
def msnr_sleeve(x, tf, setup, side, cost, seeds=0):
    d = EO.oriented(x, side); z = EO.zones(d, setup)
    t = EO.run(d, z, tf, side, cost)
    pl = [float(EO.run(d, z, tf, side, cost, seed=k).r.mean()) for k in range(seeds)]
    return t, pl


def ema9_sleeve(x, tf, cost, seeds=0):
    d = g.clean(x)
    sig = g.setups(d, g.bias_series(d, "both"), k=2)

    def go(s):
        t = g.run(d, s, EMA_HOLD[tf], cost=cost)
        if t.empty:
            return pd.DataFrame(columns=["t_in", "t_out", "side", "risk", "r", "r2"])
        return t.assign(r=t.R, r2=t.R - cost / t.risk)[["t_in", "t_out", "side", "risk", "r", "r2"]]
    return go(sig), [float(go(g.placebo(d, sig, k)).r.mean()) for k in range(seeds)]


def ea_msnr_sleeve(h1, cost, seeds=0):
    m.load_h1 = lambda: h1
    e.COST = cost
    fr = b.frames()
    t = b.candidates(fr)["EA+MSNR 1h"]()
    e.COST = 2 * cost
    t2 = b.candidates(fr)["EA+MSNR 1h"]()
    e.COST = cost
    pl = [float(b.candidates(fr, rand_seed=k)["EA+MSNR 1h"]().r.mean()) for k in range(seeds)]
    t = t.assign(r2=t2.r.values if len(t2) == len(t) else np.nan, risk=np.nan)
    return t, pl


def stats(t, mn):
    if not len(t):
        return dict(trades=0, min_trades=mn)
    a, bb = t[t.t_in < SPLIT], t[t.t_in >= SPLIT]
    months = max(1.0, (t.t_out.max() - t.t_in.min()).days / 30.4)
    yr = t.groupby(pd.DatetimeIndex(t.t_out).year).r.sum()
    return dict(trades=len(t), per_month=round(len(t) / months, 1), win_pct=round(float((t.r > 0.05).mean() * 100), 1),
                avg_r=round(float(t.r.mean()), 4), avg_r_2009_2017=round(float(a.r.mean()), 4) if len(a) else None,
                avg_r_2018_2026=round(float(bb.r.mean()), 4) if len(bb) else None, avg_r_2x_cost=round(float(t.r2.mean()), 4),
                avg_stop_usd=round(float(t.risk.mean()), 2) if t.risk.notna().any() else None, total_r=round(float(t.r.sum()), 1),
                worst_drop_r=round(T.dd(t.sort_values("t_out").r.values), 1), years_positive=f"{int((yr > 0).sum())}/{len(yr)}", min_trades=mn)


def all_sleeves():
    out = [(f"{s} {sd} {tf}", "msnr", tf, s, sd) for s in ("fresh_v", "qm") for sd in ("long", "short") for tf in TFS]
    out += [(f"EMA9 {tf}", "ema9", tf, None, None) for tf in EMA_HOLD]
    out += [("EA+MSNR 1h", "ea", "1h", None, None)]
    return out


def run_sleeve(kind, fr, tf, setup, side, cost, seeds):
    if kind == "msnr":
        return msnr_sleeve(fr[tf], tf, setup, side, cost, seeds)
    if kind == "ema9":
        return ema9_sleeve(fr[tf], tf, cost, seeds)
    return ea_msnr_sleeve(fr["1h"], cost, seeds)


# ----------------------------------------------------------------- stages
def stage_n(m1, res):
    seg = m1["2014-01-01":"2021-12-31"]
    lr = np.diff(np.log(seg.close.values))
    rows = {}
    for seed in (0, 1, 2):
        rng = np.random.default_rng(seed)
        s = pd.Series(np.exp(np.log(1300.0) + np.r_[0.0, np.cumsum(lr * rng.choice([-1.0, 1.0], size=len(lr)))]), index=seg.index)
        fr = {tf: (lambda x: x.set_axis(["open", "high", "low", "close"], axis=1))(s.resample(tf).agg(["first", "max", "min", "last"]).dropna())
              for tf in ("1h", "2h", "4h")}
        for setup in ("fresh_v", "qm"):
            for tf in ("1h", "4h"):
                for side in ("long", "short"):
                    d = EO.oriented(fr[tf], side); z = EO.zones(d, setup)
                    rows.setdefault(f"{setup} EA order", []).append(float(EO.run(d, z, tf, side, 0.0).r.mean()))
                    rows.setdefault(f"{setup} repo order", []).append(
                        float(EO.run(d, EO.zones(d, setup, window=10 ** 9, first_per_bar=False), tf, side, 0.0, repo_order=True).r.mean()))
        for tf in ("2h", "4h"):
            rows.setdefault("EMA9", []).append(float(ema9_sleeve(fr[tf], tf, 0.0)[0].r.mean()))
        t0 = time.time()
        rows.setdefault("EA+MSNR", []).append(float(ea_msnr_sleeve(fr["1h"], 0.0)[0].r.mean()))
        print(f"no-edge seed {seed} done (EA+MSNR {time.time() - t0:.0f}s)", {k: round(float(np.mean(v)), 3) for k, v in rows.items()}, flush=True)
    res["N"] = {k: dict(avg_r=round(float(np.mean(v)), 3), runs=len(v), usable=bool(-0.08 <= np.mean(v) <= 0.05)) for k, v in rows.items()}
    save(res)


def stage_s(m1, res):
    fr = frames_from(m1)
    res.setdefault("S", {}); cache = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}
    for name, kind, tf, setup, side in all_sleeves():
        if name in res["S"] and name in cache:
            continue
        t0 = time.time()
        t, pl = run_sleeve(kind, fr, tf, setup, side, COST, 10)
        mn = 150 if tf in ("12h", "1D") else 300
        s = stats(t, mn)
        s["placebo_avg_r_mean"], s["placebo_avg_r_max"] = round(float(np.mean(pl)), 4), round(float(np.max(pl)), 4)
        s["pass1"] = bool(s["trades"] >= mn and (s["avg_r_2009_2017"] or -9) >= 0.05 and (s["avg_r_2018_2026"] or -9) >= 0.05
                          and s["avg_r_2x_cost"] > 0 and s["avg_r"] > s["placebo_avg_r_max"])
        res["S"][name] = s; cache[name] = t
        CACHE.write_bytes(pickle.dumps(cache)); save(res)
        print(f"S {name} ({time.time() - t0:.0f}s)", {k: v for k, v in s.items() if k not in ("min_trades", "per_month", "avg_stop_usd")}, flush=True)
    live = pd.concat([cache[k].assign(w=w)[["t_in", "t_out", "r", "r2", "w"]] for k, w in LIVE_W.items()])
    p = T.port_stats(live); p["usd_at_0.30pct_of_10k"] = round(p["total_r"] * 30)
    res["live_bot_in_EA_order"] = p; save(res)
    print("live bot in EA order", p, flush=True)


def stage_h(res):
    h = L.gold()[:"2009-02-28"]
    fr = frames_from(h)
    res["H"] = {}
    for name, kind, tf, setup, side in all_sleeves():
        if not res["S"].get(name, {}).get("pass1"):
            continue
        t, pl = run_sleeve(kind, fr, tf, setup, side, COST, 10)
        mn = 30 if tf == "1D" else 60
        o = dict(trades=len(t), win_pct=round(float((t.r > 0.05).mean() * 100), 1), avg_r=round(float(t.r.mean()), 4),
                 total_r=round(float(t.r.sum()), 1), placebo_mean=round(float(np.mean(pl)), 4), placebo_max=round(float(np.max(pl)), 4))
        o["pass2"] = bool(o["trades"] >= mn and o["avg_r"] >= 0.05 and o["avg_r"] > o["placebo_mean"])
        res["H"][name] = o
        print("H", name, o, flush=True)
    save(res)


def stage_p(res):
    cache = pickle.loads(CACHE.read_bytes())
    keep = [k for k, v in res.get("H", {}).items() if v.get("pass2")]
    res["P"] = {"sleeves": keep}
    if keep:
        t = pd.concat([cache[k].assign(w=1.0, sleeve=k) for k in keep]).sort_values("t_out").reset_index(drop=True)
        p = T.port_stats(t)
        d = T.daily(t, "w"); d = d.reindex(pd.bdate_range(d.index.min(), d.index.max()), fill_value=0.0)
        p["deflated_sharpe_prob"] = dsr(d.values, N_TRIALS, 1e-4)["dsr"]
        p["r_by_year"] = {int(y): round(float(v), 1) for y, v in (t.r * t.w).groupby(pd.DatetimeIndex(t.t_out).year).sum().items()}
        p["avg_r_per_year"] = round(p["total_r"] / len(p["r_by_year"]), 1)
        p["trades_per_month"] = round(len(t) / ((t.t_out.max() - t.t_in.min()).days / 30.4), 1)
        risk_pct = 5.0 / (2 * abs(p["worst_drop_r"]))
        p["risk_pct_for_5pct_at_2x_worst_drop"] = round(risk_pct, 3)
        p["usd_per_year_on_10k_at_that_risk"] = round(p["avg_r_per_year"] * risk_pct / 100 * 10_000)
        p["worst_drop_pct_at_that_risk"] = round(abs(p["worst_drop_r"]) * risk_pct, 2)
        p["avg_year_pct_at_that_risk"] = round(p["avg_r_per_year"] * risk_pct, 2)
        p["e8_ok"] = bool(p["worst_drop_pct_at_that_risk"] < 4 and p["avg_year_pct_at_that_risk"] >= 8)
        res["P"].update(p)
    save(res)
    print("P", res["P"], flush=True)


def main(path, *stages):
    stages = stages or ("N", "S", "H", "P")
    res = load_res()
    m1 = None
    if "N" in stages or "S" in stages:
        m1 = S.load_m1(path); m1.index = utc_to_srv(m1.index); m1 = m1[~m1.index.duplicated()].sort_index()
    if "N" in stages:
        stage_n(m1, res)
    if "S" in stages:
        stage_s(m1, res)
    if "H" in stages:
        stage_h(res)
    if "P" in stages:
        stage_p(res)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
