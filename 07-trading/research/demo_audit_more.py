"""A598 (31 Dec 2026): what the test's "win rate" is made of. Akhil was told 40% (v2.2 lock) and 62% (his rule) while the
demo won about 1 trade in 4. Same list and same exit code as the reported runs (research/no_loss_close.manage2: the EA's
lock floor, slippage, no bot close in loss), but the wins are split by size: a trade his rule closes a few cents past
entry counts as a "win" in those percentages. Also how much of the list's profit sits in its few biggest and longest trades.
Usage (from 07-trading): python3 research/demo_audit_more.py /tmp/oanda_m1.parquet. Research only: no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
SPANS = (("2018-2026", "2018", "2027"), ("2018-2024", "2018", "2025"), ("2025-2026", "2025", "2027"))


def split(usd: np.ndarray, r: np.ndarray, lot: np.ndarray) -> dict:
    """Wins by size: scratch = under +0.25R (stop moved to about entry), real = +0.25R or more."""
    w = usd > 0; scratch = w & (r < 0.25); real = w & (r >= 0.25); n = max(len(usd), 1)
    f = lambda x: round(float(x.mean()), 2) if len(x) else 0.0
    return dict(trades=len(usd), win_pct=round(float(100 * w.sum() / n), 1), real_win_pct=round(float(100 * real.sum() / n), 1), scratch_win_pct=round(float(100 * scratch.sum() / n), 1),
                avg_real_win=f(usd[real]), avg_scratch_win=f(usd[scratch]), avg_loss=f(usd[~w]), usd=round(float(usd.sum())),
                usd_double_costs=round(float((usd - 20.0 * lot).sum())), usd_from_scratch_wins=round(float(usd[scratch].sum())))


def concentration(t: pd.DataFrame) -> dict:
    u = t.usd.values; order = np.sort(u)[::-1]; days = (t.t_out - t.t_in).dt.total_seconds().values / 86400.0
    top = lambda k: round(float(order[:k].sum()))
    return dict(trades=len(t), usd=round(float(u.sum())), top_1pct=top(max(len(t) // 100, 1)), top_5pct=top(max(len(t) // 20, 1)),
                without_top_1pct=round(float(u.sum())) - top(max(len(t) // 100, 1)), held_1_day_or_more=[int((days >= 1).sum()), round(float(u[days >= 1].sum()))],
                held_under_1_day=[int((days < 1).sum()), round(float(u[days < 1].sum()))], median_hours=round(float(np.median(days) * 24), 1) if len(t) else 0.0)


def parts(t, res, a, s, o, h, l, risk, lot, spread, slip) -> tuple[dict, np.ndarray]:
    """Where the re-walk leaves the list, and a fair figure. manage2 closes a trade that reaches its own exit minute at
    that minute's OPEN, so a target hit inside that minute is paid too little. fair = the walk, except that an own exit
    keeps the list's exit price when that price lies inside the exit minute's range (slippage still taken off).
    -> ({group: [trades, walk - list $, fair - list $]}, fair R per trade)."""
    rw = np.array([z[0] for z in res]); xb = np.array([z[1] for z in res], dtype=np.int64); kind = np.array([z[3] for z in res])
    rl = t.r.values; sp = np.where(s > 0, 0.0, spread); d = o[a] - (t.entry.values - spread + sp)
    ex = t.entry.values + s * rl * risk                                   # the list's own exit price
    inside = (ex >= l[xb] - d + sp - 0.02) & (ex <= h[xb] - d + sp + 0.02)
    keep = (kind == 0) & inside & (rl > rw); fair = rw.copy(); fair[keep] = rl[keep] - slip[xb[keep]] / risk[keep]
    usd = lambda r: r * risk * lot * 100.0; ls = rl <= -0.9; ws = kind == 1
    g = {"stopped in both": ls & ws, "stopped in the walk only": ws & ~ls, "stopped in the list only": ls & ~ws, "own exit in both": ~ls & ~ws}
    out = {n: [int(k.sum()), round(float((usd(rw) - usd(rl))[k].sum())), round(float((usd(fair) - usd(rl))[k].sum()))] for n, k in g.items()}
    out["own exits kept at the list's price"] = [int(keep.sum()), round(float((usd(fair) - usd(rw))[keep].sum()))]
    return out, fair


def main(path: str) -> int:
    import exit_brain as EB, exits_v23 as X, live_gates as L, no_loss_close as NLC
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True); t = t[(t.t_in >= idx[0]) & (t.t_out <= idx[-1])].reset_index(drop=True)
    risk = (t.entry - t.stop).abs().values; a = np.searchsorted(idx.values, t.t_in.values); x = np.minimum(np.searchsorted(idx.values, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1); slip = NLC.slip_array(idx); lot = t.lot.values
    for span, lo, hi in SPANS:
        k = ((t.t_in >= lo) & (t.t_in < hi)).values
        print("WINS list's own exits |", span, "|", split(t.usd.values[k], t.r.values[k], lot[k]), flush=True)
        print("SHARE |", span, "|", concentration(t[k]), flush=True)
    for label, nm, nlc in (("list's own exits walked again with stop slippage", "v2.1 (no lock)", False), ("his rule (+0.5R to entry + costs, then steps)", EB.A_NAME, True),
                           ("v2.2 lock (+1.5R to +0.5R)", EB.B_NAME, True)):
        v = np.array(X.VARIANTS[nm], dtype=np.float64)
        res = [NLC.manage2(o, h, l, slip, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]), float(t.r.iat[j]), v, X.SPREAD, nlc, NLC.BUF) for j in range(len(t))]
        r = np.array([z[0] for z in res]); usd = r * risk * lot * 100.0
        if not nlc:                                                       # how far the walk is from the list it starts from
            far = np.abs(r - t.r.values) > 0.25
            print("WALK differs from the list by more than 0.25R on", int(far.sum()), "of", len(t), "trades | list $", round(float(t.usd.sum())), "| walked $", round(float(usd.sum())),
                  "| by setup:", {n: [int(far[(t.name == n).values].sum()), round(float((usd - t.usd.values)[(t.name == n).values].sum()))] for n in sorted(t.name.unique())}, flush=True)
            pr, fair = parts(t, res, a, s, o, h, l, risk, lot, X.SPREAD, slip); fusd = fair * risk * lot * 100.0
            print("WALKPARTS [trades, walk - list $, fair - list $] |", pr, "| fair total $", round(float(fusd.sum())), flush=True)
            print("WALKPARTS stopped in the walk only, by setup:", {n: int(((np.array([z[3] for z in res]) == 1) & (t.r.values > -0.9) & (t.name == n).values).sum()) for n in sorted(t.name.unique())}, flush=True)
            for span, lo, hi in SPANS + (("2016-2026", "2016", "2027"),):
                k = ((t.t_in >= lo) & (t.t_in < hi)).values
                print("WINS list's own exits, fair re-walk |", span, "|", split(fusd[k], fair[k], lot[k]), flush=True)
        for span, lo, hi in SPANS:
            k = ((t.t_in >= lo) & (t.t_in < hi)).values
            print("WINS", label, "|", span, "|", split(usd[k], r[k], lot[k]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
