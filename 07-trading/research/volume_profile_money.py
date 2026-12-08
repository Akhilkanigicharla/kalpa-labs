"""A451 step 2: the trial-596 volume-profile breakout added to the A442 integrated brain (I1) on the five firms at 0.30%.
Pass (section 1 of research/validation/volume-profile-2026-12-08.md): mean paid higher with no more lost accounts.
Usage (from 07-trading): python3 research/volume_profile_money.py
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import integrated_brain as I  # noqa: E402
import prop_firms as P  # noqa: E402

OUT = HERE.parent / "reports" / "volume-profile-money-2026-12-08.json"


def vp_trades() -> pd.DataFrame:
    t = pd.read_csv(A.V / "volume-profile-tpo-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    return t.assign(strategy="Volume profile breakout", w=1.0, usd_001_one=t.usd_001)


def main():
    base = P.brains()["v1.0.1 + Williams"]; a = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    a["usd_001_one"] = a.usd_001; low = a[a.strategy.isin(A.LOWER)]
    every = I.attach(pd.concat([base, low[base.columns]]), I.scores()); i1 = A.one_at_a_time(I.gate(every, "lower"))
    vp = vp_trades()[base.columns]; with_vp = pd.concat([i1[base.columns], vp]).sort_values("t_in").reset_index(drop=True)
    res = dict(grid=[])
    for fn, f in P.FIRMS.items():
        r0 = I.run(i1, f); r1 = I.run(with_vp, f); x0, x1 = P.tally(r0), P.tally(r1)
        ok = x1["lost"] <= x0["lost"] and x1["mean_paid"] > x0["mean_paid"]
        res["grid"].append(dict(firm=fn, i1=x0, i1_plus_vp=x1, passed_rule=bool(ok)))
        print(fn, "I1", x0["paid"], x0["lost"], x0["mean_paid"], "| +VP", x1["paid"], x1["lost"], x1["mean_paid"], ok, flush=True)
    res["passed_firms"] = [g["firm"] for g in res["grid"] if g["passed_rule"]]
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main())
