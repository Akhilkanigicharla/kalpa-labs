"""A546 pieces of the quant brain that need only numpy/pandas (tested in tests/test_quant_brain_parts.py):
quick-win exits, the quick/runner split, and gold's macro inputs from FRED. Research only, not investment advice."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MACRO = ["dxy_ret5", "dxy_ret20", "ry_chg5", "ry_chg20", "ry_level"]


def quick_exit(m: pd.DataFrame, t: pd.DataFrame, target_r: float = 1.0, spread: float = 0.20):
    """(hit, t_hit): did price reach entry + target_r x risk before the trade's own exit? Shorts need the bid to go a
    spread further (the ask has to touch). Uses 1-minute highs/lows from the minute after entry to the exit minute."""
    idx = m.index.values; hi = m.high.values; lo = m.low.values
    a = np.searchsorted(idx, t.t_in.values, "left") + 1; b = np.searchsorted(idx, t.t_out.values, "right")
    hit = np.zeros(len(t), bool); th = t.t_out.values.copy()
    e = t.entry.values; rk = np.abs(t.entry.values - t.stop.values); s = t.side.values
    for i in range(len(t)):
        if b[i] <= a[i]:
            continue
        if s[i] > 0:
            j = np.flatnonzero(hi[a[i]:b[i]] >= e[i] + target_r * rk[i])
        else:
            j = np.flatnonzero(lo[a[i]:b[i]] <= e[i] - target_r * rk[i] - spread)
        if len(j):
            hit[i] = True; th[i] = idx[a[i] + j[0]]
    return hit, pd.DatetimeIndex(th)


def split_rows(t, hit, th, share=0.5):
    """Quick half (+1R at th if hit, else the trade itself) and runner half (the trade itself)."""
    q = t.copy(); q["w"] = t.w * share; q["r"] = np.where(hit, 1.0, t.r); q["t_out"] = np.where(hit, th, t.t_out); q["name"] = t.name + " (quick)"
    rn = t.copy(); rn["w"] = t.w * (1 - share)
    return pd.concat([q, rn], ignore_index=True)


def macro_daily(csv_path):
    """FRED series -> daily inputs known the NEXT day (published after the US close)."""
    if not csv_path or not Path(csv_path).exists():
        return None
    d = pd.read_csv(csv_path, parse_dates=["date"]).set_index("date").sort_index().ffill()
    out = pd.DataFrame(index=d.index)
    out["dxy_ret5"] = np.log(d.dxy / d.dxy.shift(5)); out["dxy_ret20"] = np.log(d.dxy / d.dxy.shift(20))
    out["ry_chg5"] = d.ry - d.ry.shift(5); out["ry_chg20"] = d.ry - d.ry.shift(20); out["ry_level"] = d.ry
    out.index = out.index + pd.Timedelta(days=1, hours=23)                      # usable from the end of the next day
    return out
