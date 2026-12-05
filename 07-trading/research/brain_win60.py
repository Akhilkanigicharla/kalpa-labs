"""A396: the A395 brain's picks simulated at nearer targets, to find where the win rate reaches 60%, with the trade list.

Rules: research/validation/brain-win60-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_win60.py /tmp/gold_m1_stitched_srv.parquet [csv folder]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_mt5 as B  # noqa: E402
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "brain-win60-2026-12-05.json"
WEEK_CSV = HERE / "validation" / "brain-win60-week-2026-11-30_to_12-04.csv"
TARGETS, WIN_BAR = (0.7, 0.6, 0.5), 0.60


def choose(win_by_target: dict) -> float | None:
    """Largest target whose whole-period win rate is at least WIN_BAR."""
    ok = [t for t, w in win_by_target.items() if w >= WIN_BAR]
    return max(ok) if ok else None


def production(s: dict) -> bool:
    """Above zero in both halves and in dollars over the last two years."""
    return bool(s["r_h1"] is not None and s["r_h1"] > 0 and s["r_h2"] is not None and s["r_h2"] > 0 and s["last2y"]["usd"] > 0)


def split(t: pd.DataFrame, weeks: float) -> dict:
    fast = t.stream.str.endswith("min").values
    return dict(B.stats(t, weeks), scalp=B.stats(t[fast], weeks), slow=B.stats(t[~fast], weeks))


def main(path, folder="."):
    m1s = L.load(path); gs, ge = L.gates(m1s, extended=True); pool = B.build(m1s)
    weeks = (m1s.index[-1] - pd.Timestamp(f"{B.FIRST_YEAR}-01-01")).days / 7
    mask = B.walk_forward(pool); res = dict(targets={}); runs = {}
    for rr in TARGETS:
        runs[rr] = B.simulate(m1s, gs, ge, pool, mask, rr); res["targets"][str(rr)] = split(runs[rr], weeks)
        print(rr, {k: v for k, v in res["targets"][str(rr)].items() if k not in ("by_stream", "scalp", "slow")}, flush=True)
    pick = choose({rr: res["targets"][str(rr)]["win"] for rr in TARGETS}); res["chosen"] = pick
    if pick is not None:
        s = res["targets"][str(pick)]; res["production_grade"] = production(s)
        res["shuffled"] = split(B.simulate(m1s, gs, ge, pool, B.walk_forward(pool, shuffle=True), pick), weeks)
        t = runs[pick].copy(); t["r"] = t.r.round(3)
        t.to_csv(Path(folder) / f"brain-win60-all-trades-target-{pick}R-2013-2026.csv", index=False)
        wk = t[(t.t_in >= "2026-11-30") & (t.t_in < "2026-12-05")]; wk.to_csv(WEEK_CSV, index=False)
        res["week"] = dict(trades=int(len(wk)), wins=int((wk.r > 0).sum()), usd=round(float(wk.usd_001.sum()), 2))
        print("chosen", pick, "production", res["production_grade"], "week", res["week"], "shuffled", {k: res["shuffled"][k] for k in ("trades", "win", "r")}, flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
