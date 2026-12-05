"""A385: more-trades variants of the live EA's own settings, in the simulator that matches the live account (A384).

Rules: research/validation/more-trades-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/more_trades.py /tmp/gold_m1_stitched.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "more-trades-2026-12-05.json"
NOW = list(L.WEIGHTS)
EXTRA = ["fresh_v short 4h", "qm long 2h", "qm short 4h"]
VARIANTS = {"B now": dict(streams=NOW, news_min=120, spike=True),
            "M1 more strategies": dict(streams=NOW + EXTRA, news_min=120, spike=True),
            "M2 news block 30 min": dict(streams=NOW, news_min=30, spike=True),
            "M3 no spike filter": dict(streams=NOW, news_min=120, spike=False),
            "M4 all three": dict(streams=NOW + EXTRA, news_min=30, spike=False)}
SPLIT, Y26, WK0, WK1 = pd.Timestamp("2018-01-01"), pd.Timestamp("2026-01-10"), pd.Timestamp("2026-11-30"), pd.Timestamp("2026-12-04 17:50")


def stats(t: pd.DataFrame, weeks: float) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    h1, h2, y = t.r[t.t_in < SPLIT], t.r[t.t_in >= SPLIT], t.r[t.t_in >= Y26]
    return dict(trades=int(len(t)), per_week=round(len(t) / weeks, 1), win=round(float((t.r > 0).mean()), 3), r=f(t.r), total_r=round(float(t.r.sum()), 1),
                r_h1=f(h1), r_h2=f(h2), trades_2026=int(len(y)), r_2026=f(y), total_r_2026=round(float(y.sum()), 1),
                week_trades=int(((t.t_in >= WK0) & (t.t_in < WK1)).sum()))


def passes(v: dict, b: dict) -> bool:
    return bool(v["trades"] > b["trades"] and v["r_h1"] > 0 and v["r_h2"] > 0 and v["r_h1"] >= b["r_h1"] and v["r_h2"] >= b["r_h2"])


def main(path):
    m1s = L.load(path); weeks = (m1s.index[-1] - m1s.index[0]).days / 7; res = {}
    for name, v in VARIANTS.items():
        gs, ge = L.gates(m1s, extended=True, news_min=v["news_min"], spike=v["spike"])
        t = pd.concat([L.run(m1s, gs, ge, *k.split(), spread=L.SPREAD, cost=0.0) for k in v["streams"]], ignore_index=True)
        res[name] = stats(t, weeks)
        res[name]["by_stream"] = {k: [int(n), round(float(m), 3)] for k, n, m in zip(*[t.groupby("stream").r.agg(a).pipe(lambda s: s.index if i == 0 else s.values) for i, a in enumerate(("size", "size", "mean"))])}
        res[name]["pass"] = passes(res[name], res["B now"]) if name != "B now" else None
        print(name, {k: x for k, x in res[name].items() if k != "by_stream"}, flush=True)
        OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
