"""All-timeframes brain: the session brain (A419) + H1 and M30 Donchian with the H4 trend + M15/M5 pullback entry with the
H4 exit, at fixed risk weights; E8 replay against brain v3 and the session brain.

Rules: research/validation/all-timeframes-brain-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/all_tf_brain.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v7 as B7  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402
import trend_session as T  # noqa: E402

OUT = HERE.parent / "reports" / "all-timeframes-brain-2026-12-05.json"
CSV = HERE / "validation" / "all-timeframes-brain-trades-2009-2026.csv"
SESSION = HERE / "validation" / "session-brain-buildable-trades-2009-2026.csv"
V7 = HERE / "validation" / "brain-v7-trades-2009-2026.csv"
WEIGHTS = {"Donchian H1 (H4 trend, Asia/London)": 0.5, "Donchian M30 (H4 trend, Asia/London)": 0.35, "X 15min entry, H4 exit": 0.25, "X 5min entry, H4 exit": 0.125}
TF = {"12h buy": "12h", "Donchian H4": "H4", "Donchian H1 (H4 trend, Asia/London)": "H1", "Donchian M30 (H4 trend, Asia/London)": "M30", "X 15min entry, H4 exit": "M15", "X 5min entry, H4 exit": "M5", "News drift": "news"}


def _read(path) -> pd.DataFrame:
    t = pd.read_csv(path, parse_dates=["t_in", "t_out"]); t["side"] = np.where(t.side == "buy", 1, -1); return t


def assemble(path) -> tuple:
    """(brain v3, session brain, all-timeframes brain) as weighted trade lists."""
    v7 = _read(V7); v3 = v7[v7.strategy.isin(["12h buy", "Donchian H4"])].assign(w=1.0); sess = _read(SESSION).assign(w=1.0)
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); times, state = S.h4_state(m)
    x5 = B7.as_list(N.trades(m, closed, T.in_session(m, B7.entry_exit(m, "5min", times, state)), N.SPREAD), "X 5min entry, H4 exit", 1.0)
    low = pd.concat([v7[v7.strategy.isin(list(WEIGHTS)[:3])], x5]); low = low.assign(w=low.strategy.map(WEIGHTS))
    cols = ["strategy", "w", "t_in", "t_out", "side", "entry", "stop", "usd_001", "r"]
    return v3[cols].reset_index(drop=True), sess[cols].reset_index(drop=True), pd.concat([sess[cols], low[cols]]).sort_values("t_in").reset_index(drop=True)


def taken_by_tf(t: pd.DataFrame, balance: float = 10_000.0, risk: float = 0.50) -> dict:
    """Per timeframe: trades in the list, how many of the 2025-26 ones a $10K account can place (0.01 lot within 1.5 x its budget), average R."""
    import e8_account as E
    out = {}
    for k, g in t.groupby("strategy"):
        rec = g[g.t_in >= "2025-01-01"]; can = [E.lots(balance, d, risk * w) > 0 for d, w in zip((rec.entry - rec.stop).abs(), rec.w)]
        out[TF[k]] = dict(trades=int(len(g)), a_year=round(len(g) / 17.7, 0), avg_r=round(float(g.r.mean()), 3), weight=float(g.w.iloc[0]), placeable_2025_26=round(float(np.mean(can)), 2) if len(can) else None)
    return out


def main(path):
    v3, sess, allb = assemble(path); res = dict(members=taken_by_tf(allb), brains={}, e8={})
    for name, t in (("brain v3", v3), ("session brain", sess), ("all-timeframes brain", allb)):
        res["brains"][name] = B7.wsummary(t); res["e8"][name] = {f"{r_:.2f}%": B7.e8w(t, r_) for r_ in (0.50, 0.30)}; print(name, res["brains"][name], res["e8"][name], flush=True)
    res["more_money_vs_session"] = B7.more_money(res["brains"]["session brain"], res["brains"]["all-timeframes brain"], res["e8"]["session brain"]["0.50%"], res["e8"]["all-timeframes brain"]["0.50%"])
    print("members", res["members"]); print("more money vs session brain:", res["more_money_vs_session"])
    allb.assign(side=np.where(allb.side > 0, "buy", "sell"), r=allb.r.round(3), timeframe=allb.strategy.map(TF)).to_csv(CSV, index=False); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
