"""A442: brain + ML in one bot. The A438 "everything, one at a time" brain with the A429 ML ensemble as a gate or a
size multiplier, on every prop firm at 0.30%, over the years the ML never trained on.

Rules: research/validation/integrated-brain-2026-12-07.md section 0 (committed before results, 3a25f4f).
Needs /tmp/ml_brain_v2_preds.npz (A429 cache; rebuild with research/ml_brain_v2.py).
Usage (from 07-trading): python3 research/integrated_brain.py
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import e8_account as E  # noqa: E402
import ml_meta as M  # noqa: E402
import prop_firms as P  # noqa: E402

OUT = HERE.parent / "reports" / "integrated-brain-2026-12-07.json"
FIRST, RISK, LO, HI = "2012-01-01", 0.30, 0.5, 1.5


def scores(preds=Path("/tmp/ml_brain_v2_preds.npz")) -> pd.DataFrame:
    """Walk-forward probability p and base rate b for each all-timeframes trade, keyed by strategy and entry minute."""
    z = np.load(preds, allow_pickle=True)
    t = pd.read_csv(M.ALL, parse_dates=["t_in"]).sort_values("t_in").reset_index(drop=True)
    s = pd.DataFrame(dict(strategy=t.strategy, key=t.t_in.dt.floor("min"), p=z["ensemble_p"], b=z["ensemble_b"]))
    return s.dropna().drop_duplicates(["strategy", "key"])


def attach(t: pd.DataFrame, s: pd.DataFrame) -> pd.DataFrame:
    t = t.assign(key=t.t_in.dt.floor("min")).merge(s, on=["strategy", "key"], how="left")
    return t.drop(columns="key").sort_values("t_in").reset_index(drop=True)


def gate(t, which) -> pd.DataFrame:
    """Drop scored trades with p < b; which = 'lower' (lower timeframes only) or 'all'."""
    bad = t.p.notna() & (t.p < t.b)
    if which == "lower":
        bad &= t.strategy.isin(A.LOWER)
    return t[~bad].reset_index(drop=True)


def size(t) -> pd.DataFrame:
    m = np.where(t.p.notna(), np.clip(t.p / t.b, LO, HI), 1.0)
    return t.assign(w=t.w * m)


def variants(every: pd.DataFrame) -> dict:
    one = A.one_at_a_time
    return {"B0 everything, one at a time": one(every), "I1 ML gate on lower timeframes": one(gate(every, "lower")),
            "I2 ML gate on every scored trade": one(gate(every, "all")), "I3 ML sizing": one(size(every)),
            "I4 I1 + I3": one(size(gate(every, "lower")))}


def run(t, firm) -> pd.DataFrame:
    ti, to, d, u, u1, w = P.arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), FIRST, P.LAST)]
    return pd.DataFrame([dict(P.simulate(ti, to, d, u, u1, s0, firm, RISK, w), start=s0) for s0 in st])


def halves(rows) -> tuple:
    mid = rows.start.iloc[len(rows) // 2]; return float(rows[rows.start < mid].paid.mean()), float(rows[rows.start >= mid].paid.mean())


def judge(x, h, b0x, b0h) -> bool:
    return x["lost"] <= b0x["lost"] and x["mean_paid"] > b0x["mean_paid"] and h[0] >= b0h[0] and h[1] >= b0h[1]


def main():
    base = P.brains()["v1.0.1 + Williams"]; a = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    a["usd_001_one"] = a.usd_001; low = a[a.strategy.isin(A.LOWER)]
    every = attach(pd.concat([base, low[base.columns]]), scores())
    sc = every[every.t_in >= FIRST]; res = dict(scored_share={k: round(float(g.p.notna().mean()), 3) for k, g in sc.groupby("strategy")}, grid=[])
    V = variants(every); b0 = {}
    for fn, f in P.FIRMS.items():
        for vn, t in V.items():
            rows = run(t, f); x = P.tally(rows); h = halves(rows)
            if vn.startswith("B0"):
                b0[fn] = (x, h); ok = None
            else:
                ok = judge(x, h, *b0[fn])
            res["grid"].append(dict(variant=vn, firm=fn, trades_a_year=round(len(t[t.t_in >= FIRST]) / 11.9, 0), half1=round(h[0]), half2=round(h[1]), passed_rule=ok, **x))
            print(vn, "|", fn, x["paid"], x["lost"], x["mean_paid"], round(h[0]), round(h[1]), ok, flush=True)
    g = pd.DataFrame(res["grid"]); w = g[g.passed_rule == True]  # noqa: E712
    res["pick"] = w.sort_values("mean_paid", ascending=False).iloc[0].to_dict() if len(w) else None
    OUT.write_text(json.dumps(res, indent=1, default=float)); print("pick", res["pick"]); return 0


if __name__ == "__main__":
    sys.exit(main())
