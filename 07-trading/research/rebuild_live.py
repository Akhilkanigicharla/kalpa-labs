"""A386: strategy selection redone in the live-matched simulator (live gates, measured spread, stress cost).

Rules: research/validation/rebuild-live-rules-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/rebuild_live.py /tmp/gold_m1_stitched.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "rebuild-live-rules-2026-12-05.json"
TFS = ("1h", "2h", "4h", "6h", "8h", "12h", "1D")
SLOW = ("12h", "1D")
SPLIT, W0, W1, Y26 = pd.Timestamp("2018-01-01"), pd.Timestamp("2013-01-01"), pd.Timestamp("2019-07-01"), pd.Timestamp("2026-01-10")
STRESS = dict(spread=0.40, cost=0.20)


def stats(t: pd.DataFrame, s: pd.DataFrame) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    return dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3) if len(t) else None, r=f(t.r), total_r=round(float(t.r.sum()), 1),
                r_h1=f(t.r[t.t_in < SPLIT]), r_h2=f(t.r[t.t_in >= SPLIT]), r_stress=f(s.r),
                r_2013_2019=f(t.r[(t.t_in >= W0) & (t.t_in < W1)]), trades_2026=int((t.t_in >= Y26).sum()), total_r_2026=round(float(t.r[t.t_in >= Y26].sum()), 1))


def passes(v: dict) -> bool:
    return bool(v["trades"] >= 300 and (v["r_h1"] or -9) >= 0.05 and (v["r_h2"] or -9) >= 0.05 and (v["r_stress"] or -9) > 0)


def main(path):
    m1s = L.load(path); gs, ge = L.gates(m1s, extended=True); res = json.loads(OUT.read_text()) if OUT.exists() else {}
    for tf in TFS:
        for setup in ("fresh_v", "qm"):
            for side in ("long", "short"):
                for keep in ((True, False) if tf in SLOW else (False,)):
                    k = f"{setup} {side} {tf}" + (" (order kept through soft gates)" if keep else (" (live-EA order handling)" if tf in SLOW else ""))
                    if k in res:
                        continue
                    t = L.run(m1s, gs, ge, setup, side, tf, spread=L.SPREAD, cost=0.0, keep_soft=keep)
                    s = L.run(m1s, gs, ge, setup, side, tf, keep_soft=keep, **STRESS)
                    v = stats(t, s); v["pass"] = passes(v); res[k] = v; OUT.write_text(json.dumps(res, indent=1))
                    print(k, v, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
