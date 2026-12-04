"""A364 Test B: Akhil's session scalps (Asian range break at London, NY opening range break/fade, Asian scalp).

Pass rules: research/validation/probe-scalp-test-2026-12-04.md (written before results).
Data: HistData M1 (HF vichetkao/xauusd_dataset_2026, UTC) resampled to M5. Exits checked on M1 inside each M5
bar would be finer; here a bar that touches both stop and target counts as a stop (pessimistic).
Usage: python3 research/session_scalps.py /path/xauusd_M1.parquet. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COST = 0.40            # $/oz round trip
MIN_STOP, MAX_STOP = 1.50, 15.0
SPLIT = pd.Timestamp("2018-01-01")


def load_m5(path: str) -> pd.DataFrame:
    d = pd.read_parquet(path, columns=["time_utc", "open", "high", "low", "close"])
    d = d.set_index(pd.DatetimeIndex(d.pop("time_utc")).tz_convert("UTC").tz_localize(None)).sort_index()
    d = d[~d.index.duplicated()]
    return d.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def walk(bars: pd.DataFrame, side: int, entry: float, stop: float, target: float, until: pd.Timestamp) -> float:
    """Exit price: stop/target on later bars (both in one bar = stop); else close at `until`."""
    risk = abs(entry - stop)
    for _, b in bars.iterrows():
        if b.name > until:
            break
        hit_s = b.low <= stop if side > 0 else b.high >= stop
        hit_t = b.high >= target if side > 0 else b.low <= target
        if hit_s:
            return stop
        if hit_t:
            return target
    last = bars[bars.index <= until]
    return float(last.close.iloc[-1]) if len(last) else entry


def day_trades(d: pd.DataFrame, rng: tuple[str, str], window: tuple[str, str], mode: str, tgt_r: float,
               flat: str = "20:55") -> list[dict]:
    out = []
    for day, g in d.groupby(d.index.date):
        if pd.Timestamp(day).dayofweek >= 5:
            continue
        r = g.between_time(rng[0], rng[1], inclusive="left")
        w = g.between_time(window[0], window[1], inclusive="left")
        if len(r) < 4 or len(w) < 2:
            continue
        hi, lo = float(r.high.max()), float(r.low.min())
        mid, width = (hi + lo) / 2, hi - lo
        brk = w[(w.close > hi) | (w.close < lo)]
        if brk.empty:
            continue
        b0 = brk.iloc[0]
        up = b0.close > hi
        nxt = g[g.index > b0.name]
        if nxt.empty:
            continue
        entry = float(nxt.open.iloc[0])
        if mode == "break":
            side = 1 if up else -1
            stop = mid if tgt_r <= 2 and rng[0] == "00:00" else (lo if up else hi)
        else:                                   # fade back into range
            side = -1 if up else 1
            stop = entry + side * -1 * width
        risk = abs(entry - stop)
        if risk < MIN_STOP:
            stop = entry - side * MIN_STOP; risk = MIN_STOP
        if risk > MAX_STOP or (side > 0 and stop >= entry) or (side < 0 and stop <= entry):
            continue
        target = mid if mode == "fade" else entry + side * tgt_r * risk
        until = pd.Timestamp(f"{day} {flat}")
        ex = walk(nxt.iloc[1:] if len(nxt) > 1 else nxt, side, entry, stop, target, until)
        gross = side * (ex - entry)
        out.append(dict(t=nxt.index[0], r=(gross - COST) / risk, r2=(gross - 2 * COST) / risk))
    return out


VARIANTS = {
    "B1 Asian range break at London, 1R": (("00:00", "07:00"), ("07:00", "10:00"), "break", 1.0),
    "B2 Asian range break at London, 2R": (("00:00", "07:00"), ("07:00", "10:00"), "break", 2.0),
    "B3 NY opening range break, 1R": (("13:30", "14:00"), ("14:00", "16:00"), "break", 1.0),
    "B4 NY opening range fade": (("13:30", "14:00"), ("14:00", "16:00"), "fade", 0.0),
    "B5 Asian scalp 03-06 UTC, 1R": (("00:00", "03:00"), ("03:00", "06:00"), "break", 1.0),
}


def verdict(t: pd.DataFrame) -> dict:
    a, b = t[t.t < SPLIT], t[t.t >= SPLIT]
    res = dict(trades=len(t), win_pct=round(float((t.r > 0).mean() * 100), 1), avg_r=round(float(t.r.mean()), 3),
               avg_r_2009_2017=round(float(a.r.mean()), 3), avg_r_2018_2026=round(float(b.r.mean()), 3),
               avg_r_2x_cost=round(float(t.r2.mean()), 3), total_r=round(float(t.r.sum()), 1))
    res["pass"] = bool(len(t) >= 300 and res["avg_r_2009_2017"] >= 0.05 and res["avg_r_2018_2026"] >= 0.05
                       and res["avg_r_2x_cost"] > 0)
    return res


def main(path: str) -> int:
    d = load_m5(path)
    res = {}
    for name, (rng, win, mode, tr) in VARIANTS.items():
        t = pd.DataFrame(day_trades(d, rng, win, mode, tr))
        res[name] = verdict(t)
        print(name, res[name], flush=True)
    out = Path(__file__).resolve().parents[1] / "reports" / "session-scalps-2026-12-04.json"
    out.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
