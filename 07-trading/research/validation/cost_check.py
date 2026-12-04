"""A361: real-cost check of the final E8 bot before a paid account. Research only, not investment advice.
Reruns the final_e8.py setup at several round-trip costs ($/oz), split like the model (40% strategy cost charged
in R, 60% as extra $/oz/side on every fill), and finds the cost where the bot stops being worth running.
Usage (from 07-trading):  python3 research/validation/cost_check.py"""
import json, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE)); sys.argv = [sys.argv[0], "10000"]

BASE_RT = 1.00          # model today: $0.40 strategy round trip + $0.30/side extra = $1.00/oz round trip
FLOOR = 9_300.0
START = 10_000.0


def split(rt):
    """Round-trip $/oz -> (strategy cost in R terms, extra $/oz per side), same 40/60 split as the model."""
    if rt < 0:
        raise ValueError("cost must be >= 0")
    return round(0.40 * rt / BASE_RT, 4), round(0.30 * rt / BASE_RT, 4)


def all_in(spread, commission_per_lot_rt=6.0, slip_per_side=0.0, oz_per_lot=100):
    """Real round-trip cost $/oz from a quoted spread, a $/lot round-turn commission and slippage per side."""
    if min(spread, commission_per_lot_rt, slip_per_side) < 0 or oz_per_lot <= 0:
        raise ValueError("bad cost input")
    return round(spread + commission_per_lot_rt / oz_per_lot + 2 * slip_per_side, 4)


def verdict(row):
    return "OK" if row["net"] > 0 and row["low_eq"] > FLOOR else "FAIL"


def run(rts):
    import numpy as np, pandas as pd
    import derisk_windows as D
    V = D.V; b, em, S = V.b, V.em, V.S
    fr = V.b.frames(); win, ev = D.windows(fr["1h"])
    news = {w for w in win if not (w.hour in (20, 21) and w.dayofweek <= 3) or any(abs((w - e).total_seconds()) <= 3 * 3600 for e in ev)}
    out = []
    for rt in rts:
        strat, extra = split(rt)
        b.MSNR_COST = strat; em.e.COST = strat
        t = V.trades(fr)
        b.MSNR_COST = 0.40; em.e.COST = 0.40
        kw = dict(V.KW, mix_risk=0.003, gap_budget=0.015, derisk_at=news, extra_cost=extra)
        p, mt, ck = S.run(t, fr, kw)
        eq = ck["eq"].values; peak = np.maximum.accumulate(np.r_[START, eq])[1:]
        d = S.daily_table(ck)
        row = dict(rt=rt, trades=int(len(p)), net=round(float(p.pnl.sum())), low_eq=round(float(eq.min())),
                   worst_drop=round(float((peak - eq).max())), worst_day=round(float(d.low.min())),
                   floor_stop="floor" in set(p.exit.astype(str)) or float(eq.min()) <= FLOOR)
        row["verdict"] = verdict(row)
        out.append(row); print(row, flush=True)
    return out


if __name__ == "__main__":
    rts = [0.52, 0.72, 1.00, 1.25, 1.50, 1.75, 2.00]
    res = dict(item="A361", base_rt=BASE_RT, rows=run(rts))
    (HERE.parent.parent / "reports" / "cost-check-2026-12-05.json").write_text(json.dumps(res, indent=1, default=str))
