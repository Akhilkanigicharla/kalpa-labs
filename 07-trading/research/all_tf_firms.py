"""A438: the all-timeframes brain on every prop firm, with and without one-lower-timeframe-trade-at-a-time, and the
"everything" brain (v1.0.1 + Williams + lower timeframes, one at a time). Uses research/prop_firms.py unchanged.

Rules: research/validation/all-tf-firms-2026-12-07.md section 0 (committed before results, 6d4cffa).
Usage (from 07-trading): python3 research/all_tf_firms.py
Research only, not investment advice."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import e8_account as E  # noqa: E402
import prop_firms as P  # noqa: E402

OUT = HERE.parent / "reports" / "all-tf-firms-2026-12-07.json"
V = HERE / "validation"
LOWER = ["Donchian H1 (H4 trend, Asia/London)", "Donchian M30 (H4 trend, Asia/London)", "X 15min entry, H4 exit", "X 5min entry, H4 exit"]


def one_at_a_time(t: pd.DataFrame) -> pd.DataFrame:
    """Drop a lower-timeframe trade that starts while another lower-timeframe trade is open."""
    t = t.sort_values("t_in").reset_index(drop=True); keep = []; busy = pd.Timestamp("1900-01-01")
    for r in t.itertuples():
        if r.strategy in LOWER:
            if r.t_in < busy:
                keep.append(False); continue
            busy = r.t_out
        keep.append(True)
    return t[keep].reset_index(drop=True)


def brains() -> dict:
    a = pd.read_csv(V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    base = P.brains()["v1.0.1 + Williams"]; low = a[a.strategy.isin(LOWER)]
    every = pd.concat([base, low[base.columns]]).sort_values("t_in").reset_index(drop=True)
    return {"all-timeframes": a, "all-timeframes, one at a time": one_at_a_time(a), "everything, one at a time": one_at_a_time(every)}


def main():
    prev = pd.DataFrame(json.loads((HERE.parent / "reports" / "prop-firms-2026-12-07.json").read_text())["grid"])
    bar = {(f, r): float(g[g.lost_share <= P.MAX_LOST].mean_paid.max()) if (g.lost_share <= P.MAX_LOST).any() else 0.0 for (f, r), g in prev.groupby(["firm", "risk"])}
    res = dict(bar={f"{f} {r:.2f}%": v for (f, r), v in bar.items()}, grid=[])
    for (bn, t), (fn, f), risk in itertools.product(brains().items(), P.FIRMS.items(), (0.30, 0.50)):
        ti, to, d, u, u1, w = P.arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), P.FIRST, P.LAST)]
        x = P.tally(pd.DataFrame([P.simulate(ti, to, d, u, u1, s0, f, risk, w) for s0 in st]))
        ok = x["lost_share"] <= P.MAX_LOST and x["mean_paid"] > bar[(fn, risk)]
        res["grid"].append(dict(brain=bn, firm=fn, risk=risk, trades_a_year=round(len(t) / 17.9, 0), passed_rule=bool(ok), **x))
        print(bn, fn, risk, x["passed"], x["paid"], x["lost"], x["mean_paid"], "bar", bar[(fn, risk)], ok, flush=True)
    g = pd.DataFrame(res["grid"]); w = g[g.passed_rule]
    res["pick"] = w.sort_values("mean_paid", ascending=False).iloc[0].to_dict() if len(w) else None
    OUT.write_text(json.dumps(res, indent=1, default=float)); print("pick", res["pick"]); return 0


if __name__ == "__main__":
    sys.exit(main())
