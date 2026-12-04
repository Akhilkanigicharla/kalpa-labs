"""A369 engine check: the research simulator (src/smc.simulate, one trade at a time) lets the earliest-KNOWN zone
take the trade even when another pending zone was touched first, and then drops that other trade after the fact.
This file measures how much that adds, on no-edge data and on real gold.

1. No-edge data: real M1 gold moves with random signs (no strategy can have an edge). Repo order vs clock order.
2. Real gold 2009-2026, fixed $0.40/oz: the four live fresh_v strategies and every timeframe 1h..1d, both orders,
   with 10 clock-order placebo runs.
Usage (from 07-trading): python3 research/engine_check.py /path/xauusd_M1.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import gold_ema9_msnr as g  # noqa: E402
import scalp14 as S  # noqa: E402
import tf_ladder as T  # noqa: E402
from winner_anatomy import utc_to_srv  # noqa: E402

TFS = ("1h", "2h", "4h", "6h", "8h", "12h", "1D")


def oriented(x, side):
    real = g.clean(x)
    if side == "long":
        return real
    return pd.DataFrame({"open": 1 / real.open, "high": 1 / real.low, "low": 1 / real.high, "close": 1 / real.close}, index=real.index)


def run(d, zones, tf, side, chrono, cost, seed=None):
    zk, top, stop = zones
    c = d.close.values
    if seed is not None:
        rng = np.random.default_rng(seed)
        mask = np.ones(len(d), bool); mask[zk] = False; mask[:30] = False; mask[-30:] = False
        j = rng.choice(np.nonzero(mask)[0], size=len(zk)); base = c[zk]
        top, stop, zk = c[j] * (1 + (top - base) / base), c[j] * (1 + (stop - base) / base), j
        o_ = np.argsort(zk, kind="stable"); zk, top, stop = zk[o_], top[o_], stop[o_]
    wait, hold = T.PARAMS[tf]
    a = (d.high.values, d.low.values, c, d.open.values, zk, top, stop, wait, hold, 2.0)
    eb, xb, en, st, x1, _ = T._simulate_chrono(*a) if chrono else T._simulate(*a, 0)
    if side == "long":
        gross, risk = x1 - en, en - st
    else:
        gross, risk = 1 / en - 1 / x1, 1 / st - 1 / en
    return pd.DataFrame(dict(t_in=d.index[eb], t_out=d.index[xb], risk=risk, r=(gross - cost) / risk, r2=(gross - 2 * cost) / risk))


def brief(t):
    a, b = t[t.t_in < T.SPLIT], t[t.t_in >= T.SPLIT]
    yr = t.groupby(t.t_out.dt.year).r.sum()
    return dict(trades=len(t), win_pct=round(float((t.r > 0.05).mean() * 100), 1), avg_r=round(float(t.r.mean()), 4),
                avg_r_2009_2017=round(float(a.r.mean()), 4), avg_r_2018_2026=round(float(b.r.mean()), 4),
                avg_r_2x_cost=round(float(t.r2.mean()), 4), total_r=round(float(t.r.sum()), 1),
                worst_drop_r=round(T.dd(t.sort_values("t_out").r.values), 1), years_positive=f"{int((yr > 0).sum())}/{len(yr)}")


def main(path):
    m1 = S.load_m1(path)
    m1.index = utc_to_srv(m1.index); m1 = m1[~m1.index.duplicated()].sort_index()
    res = {"no_edge_data": {}, "real_gold": {}}
    # 1. no-edge data
    seg = m1["2014-01-01":"2021-12-31"]
    lr = np.diff(np.log(seg.close.values))
    for seed in (0, 1, 2):
        rng = np.random.default_rng(seed)
        s = pd.Series(np.exp(np.log(1300.0) + np.r_[0.0, np.cumsum(lr * rng.choice([-1.0, 1.0], size=len(lr)))]), index=seg.index)
        for tf in ("1h", "4h"):
            x = s.resample(tf).agg(["first", "max", "min", "last"]).dropna(); x.columns = ["open", "high", "low", "close"]
            for side in ("long", "short"):
                d = oriented(x, side); z = T.zones_for(d)
                a, b = run(d, z, tf, side, False, 0.0), run(d, z, tf, side, True, 0.0)
                res["no_edge_data"][f"seed{seed} {tf} {side}"] = dict(
                    repo_order_avg_r=round(float(a.r.mean()), 3), repo_order_win_pct=round(float((a.r > 0).mean() * 100), 1),
                    clock_order_avg_r=round(float(b.r.mean()), 3), clock_order_win_pct=round(float((b.r > 0).mean() * 100), 1))
    v = pd.DataFrame(res["no_edge_data"]).T
    res["no_edge_summary"] = {k: round(float(v[k].mean()), 3) for k in v}
    print("no-edge data, average of 12 runs:", res["no_edge_summary"], flush=True)
    # 2. real gold
    frames = {tf: m1.resample(tf).agg(S.AGG).dropna() for tf in TFS}
    book = {}
    for tf in TFS:
        for side in ("long", "short"):
            d = oriented(frames[tf], side); z = T.zones_for(d)
            a, b = run(d, z, tf, side, False, T.COST), run(d, z, tf, side, True, T.COST)
            pl = [float(run(d, z, tf, side, True, T.COST, seed=k).r.mean()) for k in range(10)]
            o = dict(live=(tf, side) in T.LIVE, repo_order=brief(a), clock_order=brief(b),
                     clock_placebo_avg_r_mean=round(float(np.mean(pl)), 4), clock_placebo_avg_r_max=round(float(np.max(pl)), 4))
            o["real_edge_clock_order"] = bool(b.r.mean() > max(pl) and o["clock_order"]["avg_r_2009_2017"] >= 0.05
                                              and o["clock_order"]["avg_r_2018_2026"] >= 0.05 and o["clock_order"]["avg_r_2x_cost"] > 0)
            res["real_gold"][f"{tf} {side}"] = o
            if (tf, side) in T.LIVE:
                book[(tf, side)] = (a.assign(w=T.LIVE[(tf, side)]), b.assign(w=T.LIVE[(tf, side)]))
            print(tf, side, "| repo order", o["repo_order"]["avg_r"], "| clock order", o["clock_order"], "| placebo mean/max",
                  o["clock_placebo_avg_r_mean"], o["clock_placebo_avg_r_max"], "| edge", o["real_edge_clock_order"], flush=True)
    for k, name in ((0, "live_four_repo_order"), (1, "live_four_clock_order")):
        t = pd.concat([v[k] for v in book.values()])
        p = T.port_stats(t); p["total_r_2x_cost"] = round(float((t.r2 * t.w).sum()), 1)
        p["usd_at_0.30pct_of_10k"] = round(p["total_r"] * 30)
        res[name] = p
        print(name, p, flush=True)
    (HERE.parent / "reports" / "engine-check-2026-12-04.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
