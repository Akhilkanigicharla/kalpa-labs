"""A398: push the scalping brain to a 67% win rate: nearer targets on the same picks, and a stricter brain.

Rules: research/validation/brain-win67-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_win67.py /tmp/gold_m1_stitched_srv.parquet [csv folder]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_mt5 as B  # noqa: E402
import brain_win60 as W  # noqa: E402
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "brain-win67-2026-12-05.json"
WEEK_CSV = HERE / "validation" / "brain-win67-week-2026-11-30_to_12-04.csv"
RUNS = {"target 0.4R, top 30%": (0.4, 0.70), "target 0.3R, top 30%": (0.3, 0.70), "target 0.25R, top 30%": (0.25, 0.70), "target 0.5R, top 10%": (0.5, 0.90)}
WIN_BAR = 0.67


def breakeven(target: float) -> float:
    return 1.0 / (1.0 + target)


def choose(res: dict) -> str | None:
    """Among runs at WIN_BAR or more, the one with the highest average R."""
    ok = [k for k, s in res.items() if s["win"] >= WIN_BAR]
    return max(ok, key=lambda k: res[k]["r"]) if ok else None


def main(path, folder="."):
    m1s = L.load(path); gs, ge = L.gates(m1s, extended=True); pool = B.build(m1s)
    weeks = (m1s.index[-1] - pd.Timestamp(f"{B.FIRST_YEAR}-01-01")).days / 7
    masks = {p: B.walk_forward(pool, pick=p) for p in sorted({p for _, p in RUNS.values()})}
    res = dict(runs={}); trades = {}
    for name, (rr, p) in RUNS.items():
        trades[name] = B.simulate(m1s, gs, ge, pool, masks[p], rr)
        res["runs"][name] = dict(W.split(trades[name], weeks), breakeven=round(breakeven(rr), 3))
        print(name, {k: v for k, v in res["runs"][name].items() if k not in ("by_stream", "scalp", "slow")}, flush=True)
    pick = choose(res["runs"]); res["chosen"] = pick
    if pick is not None:
        rr, p = RUNS[pick]; res["production_grade"] = W.production(res["runs"][pick])
        res["shuffled"] = W.split(B.simulate(m1s, gs, ge, pool, B.walk_forward(pool, shuffle=True, pick=p), rr), weeks)
        t = trades[pick].copy(); t["r"] = t.r.round(3)
        t.to_csv(Path(folder) / "brain-win67-all-trades-2013-2026.csv", index=False)
        wk = t[(t.t_in >= "2026-11-30") & (t.t_in < "2026-12-05")]; wk.to_csv(WEEK_CSV, index=False)
        res["week"] = dict(trades=int(len(wk)), wins=int((wk.r > 0).sum()), usd=round(float(wk.usd_001.sum()), 2),
                           avg_win=round(float(wk.usd_001[wk.r > 0].mean()), 2), avg_loss=round(float(wk.usd_001[wk.r <= 0].mean()), 2))
        if p != B.PICK:                                    # the EA cut-off for a stricter brain, from the shipped model (same data, same seed)
            lab = pool[B.FEATURES].notna().all(axis=1).values & pool.ok.values & (pool.end.values < np.datetime64(m1s.index[-1]))
            V = pool[B.FEATURES].values; sc = B.fit(V[lab], (pool.r.values[lab] > 0).astype(int)).predict_proba(V[lab])[:, 1]
            res["cut"] = dict(shipped=round(float(np.quantile(sc, B.PICK)), 4), strict=round(float(np.quantile(sc, p)), 4))
        print("chosen", pick, "production", res["production_grade"], "week", res["week"], "shuffled", {k: res["shuffled"][k] for k in ("trades", "win", "r")}, res.get("cut"), flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
