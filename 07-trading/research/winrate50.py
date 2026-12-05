"""A387: win rate above 50% on every timeframe, in the live-matched simulator.

Rules: research/validation/winrate-50-live-rules-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/winrate50.py /tmp/gold_m1_stitched.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "winrate-50-live-rules-2026-12-05.json"
TFS = ("5min", "15min", "30min", "1h", "2h", "4h", "12h")
TARGETS = (2.0, 1.0, 0.75, 0.5)
SPLIT, Y26 = pd.Timestamp("2018-01-01"), pd.Timestamp("2026-01-10")
STRESS = dict(spread=0.40, cost=0.20)


def stats(t: pd.DataFrame, weeks: float) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    return dict(trades=int(len(t)), per_week=round(len(t) / weeks, 1), win=round(float((t.r > 0).mean()), 3) if len(t) else None, r=f(t.r),
                total_r=round(float(t.r.sum()), 1), r_h1=f(t.r[t.t_in < SPLIT]), r_h2=f(t.r[t.t_in >= SPLIT]),
                trades_2026=int((t.t_in >= Y26).sum()), total_r_2026=round(float(t.r[t.t_in >= Y26].sum()), 1))


def passes(v: dict) -> bool:
    return bool((v.get("win") or 0) > 0.50 and (v.get("r_h1") or -9) > 0 and (v.get("r_h2") or -9) > 0 and (v.get("r_stress") or -9) > 0)


def main(path):
    import ea_order as EO
    for tf in ("5min", "15min", "30min"):
        EO.PARAMS.setdefault(tf, (20, 48))
    m1s = L.load(path); gs, ge = L.gates(m1s, extended=True); weeks = (m1s.index[-1] - m1s.index[0]).days / 7
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    for rr in TARGETS:
        allt, alls = [], []
        for tf in TFS:
            for side in ("long", "short"):
                k = f"{rr}R fresh_v {side} {tf}"
                t = L.run(m1s, gs, ge, "fresh_v", side, tf, rr=rr, spread=L.SPREAD, cost=0.0)
                s = L.run(m1s, gs, ge, "fresh_v", side, tf, rr=rr, **STRESS)
                v = stats(t, weeks); v["r_stress"] = round(float(s.r.mean()), 3) if len(s) else None; v["pass"] = passes(v); res[k] = v
                allt.append(t); alls.append(s)
                print(k, {a: v[a] for a in ("trades", "win", "r", "r_h1", "r_h2", "r_stress", "pass")}, flush=True)
        a, s = pd.concat(allt), pd.concat(alls)
        v = stats(a, weeks); v["r_stress"] = round(float(s.r.mean()), 3); v["pass"] = passes(v); res[f"{rr}R all timeframes together"] = v
        print("==", rr, "ALL", v, flush=True); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
