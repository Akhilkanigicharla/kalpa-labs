"""A378: Akhil's own bot collection re-tested on the bots' own timeframes with the corrected method.

Pass rules: research/validation/own-bots-retest-2026-12-05.md section 0 (committed before results).
The bots' rules are our own re-implementation in drive_bots_standalone.py (3 Dec 2026), used unchanged.
Usage (from 07-trading): python3 research/own_bots_retest.py /path/xauusd_M1.parquet [noedge|real]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import drive_bots_standalone as D  # noqa: E402
import scalp14 as S  # noqa: E402

RUNS = [("goldtrend", "15min", {}), ("goldtrend", "1h", {}), ("ict_sweep", "1h", {}),
        ("hybrid", "5min", {}), ("hybrid", "15min", {}), ("hybrid", "1h", {}),
        ("raja", "15min", {}), ("raja", "1h", {}),
        ("fib", "5min", {}), ("fib", "15min", {}), ("fib", "1h", {}),
        ("architecture", "1h", {"scaled": True}), ("architecture", "1h", {"scaled": True, "loose": True})]
OUT = HERE.parent / "reports" / "own-bots-retest-2026-12-05.json"


def frame(ohlc: pd.DataFrame) -> pd.DataFrame:
    return D._frame(ohlc, D.server_time(ohlc.index))


def label(name, tf, kw):
    return f"{name} {tf}" + (" loose" if kw.get("loose") else "") + (" (ATR-scaled)" if name == "architecture" and not kw.get("loose") else "")


def no_edge(m1: pd.DataFrame) -> dict:
    seg = m1["2014-01-01":"2021-12-31"]
    lr = np.diff(np.log(seg.close.values)); acc = {}
    for seed in (0, 1, 2):
        rng = np.random.default_rng(seed)
        s = pd.Series(np.exp(np.log(1300.0) + np.r_[0.0, np.cumsum(lr * rng.choice([-1.0, 1.0], size=len(lr)))]), index=seg.index)
        fr = {}
        for tf in ("15min", "1h"):
            x = s.resample(tf).agg(["first", "max", "min", "last"]).dropna(); x.columns = ["open", "high", "low", "close"]
            fr[tf] = frame(x)
        for name, tf, kw in RUNS:
            if tf == "5min":
                continue
            tr = D.STRATEGIES[name](fr[tf], **kw)
            if tr:
                t = pd.DataFrame(tr)
                acc.setdefault(label(name, tf, kw), []).append((float((t.move / t.size_dist).mean()), len(t)))
        print("no-edge seed", seed, {k: round(v[-1][0], 3) for k, v in acc.items()}, flush=True)
    out = {k: dict(avg_r=round(float(np.average([a for a, _ in v], weights=[n for _, n in v])), 3), trades=int(sum(n for _, n in v))) for k, v in acc.items()}
    for v in out.values():
        v["usable"] = bool(-0.08 <= v["avg_r"] <= 0.05) if v["trades"] >= 200 else None
    return out


def passes(o: dict) -> bool:
    """Section 0 rule: 300+ trades, both halves >= +0.05R, > 0 at 2x cost, profit above the random-entry average."""
    rand = o.get("random_avg_profit_usd")
    return bool((o.get("trades") or 0) >= 300 and (o.get("first_half_avg_r") or -9) >= 0.05
                and (o.get("second_half_avg_r") or -9) >= 0.05 and (o.get("avg_r_2x_cost") or -9) > 0
                and rand is not None and (o.get("profit_usd") or -1e9) > rand)


def real(m1: pd.DataFrame, res: dict):
    fr = {tf: frame(m1.resample(tf).agg(S.AGG).dropna()) for tf in ("5min", "15min", "1h")}
    res.setdefault("runs", {})
    for name, tf, kw in RUNS:
        k = label(name, tf, kw)
        if k in res["runs"]:
            continue
        t0 = time.time()
        r = D.evaluate(name, fr[tf], f"HistData M1 -> {tf}, 2009-2026", **kw)
        rb = r.get("random_baseline", {})
        rand = rb.get("profit_mean")
        o = {x: r.get(x) for x in ("trades", "win_rate", "avg_r", "profit_usd", "worst_drop_usd", "years_positive", "first_half_avg_r", "second_half_avg_r")}
        o["avg_r_2x_cost"] = r["cost_2x"]["avg_r"]; o["random_baseline"] = rb; o["random_avg_profit_usd"] = rand
        o["pass"] = passes(o)
        res["runs"][k] = o
        OUT.write_text(json.dumps(res, indent=1, default=str))
        print(f"{k} ({time.time() - t0:.0f}s)", {x: v for x, v in o.items() if x != "random_baseline"}, "| random:", rb, flush=True)


def main(path, what="all"):
    m1 = S.load_m1(path)
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    if what in ("all", "noedge"):
        res["no_edge"] = no_edge(m1); OUT.write_text(json.dumps(res, indent=1, default=str))
        print("no-edge", res["no_edge"], flush=True)
    if what in ("all", "real"):
        real(m1, res)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
