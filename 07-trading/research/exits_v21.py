"""A566 (24 Dec 2026): profit-protection exits on the v1.8 / v2.x trade list, asked after Akhil saw demo trades go into
profit and close at a loss. Same entries as research/validation/final-bot-account-trades.csv (variant v1.8, fixed $10K,
2016-2026); only the exit changes. Exits are replayed on OANDA 1-minute prices from entry to the list's own exit; if no
new exit level is hit, the trade ends exactly as the list says (so "now" is the list itself). Cost $0.20 an ounce on
every new exit. Inside a minute the stop is checked before any profit level (conservative).
Usage (from 07-trading): python3 research/exits_v21.py /tmp/oanda_m1.parquet [out_dir]. Research only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
SPREAD = 0.20
NAN = np.nan
# name: (move stop after +R, to +R, trail distance R, take profit R, partial at R, partial share, max hours, keep share of peak)
VARIANTS = {
    "now":               (NAN, 0.0, NAN, NAN, NAN, 0.0, NAN, 0.0),
    "breakeven_0.5R":    (0.5, 0.05, NAN, NAN, NAN, 0.0, NAN, 0.0),
    "breakeven_1R":      (1.0, 0.05, NAN, NAN, NAN, 0.0, NAN, 0.0),
    "lock_0.5R_at_1.5R": (1.5, 0.5, NAN, NAN, NAN, 0.0, NAN, 0.0),
    "trail_1R_from_1R":  (1.0, 0.05, 1.0, NAN, NAN, 0.0, NAN, 0.0),
    "trail_1.5R_from_2R": (2.0, 0.5, 1.5, NAN, NAN, 0.0, NAN, 0.0),
    "half_at_1R_then_be": (1.0, 0.0, NAN, NAN, 1.0, 0.5, NAN, 0.0),
    "sir_be_0.25R_trail_0.5R": (0.25, 0.05, 0.5, NAN, NAN, 0.0, NAN, 0.0),   # Akhil 24 Dec: once in profit, stop to breakeven + costs, then trail
    "sir_be_0.5R_trail_1R": (0.5, 0.05, 1.0, NAN, NAN, 0.0, NAN, 0.0),
    "sir_be_0.1R_trail_0.3R": (0.1, 0.05, 0.3, NAN, NAN, 0.0, NAN, 0.0),
    "keep_50pct_of_peak_from_0.5R": (0.5, 0.05, NAN, NAN, NAN, 0.0, NAN, 0.5),   # Akhil 24 Dec: lock a % of open profit
    "keep_70pct_of_peak_from_1R": (1.0, 0.05, NAN, NAN, NAN, 0.0, NAN, 0.7),
    "keep_50pct_of_peak_from_1R": (1.0, 0.05, NAN, NAN, NAN, 0.0, NAN, 0.5),
    "keep_33pct_of_peak_from_1R": (1.0, 0.05, NAN, NAN, NAN, 0.0, NAN, 0.33),
    "time_exit_8h":      (NAN, 0.0, NAN, NAN, NAN, 0.0, 8.0, 0.0),
    "time_exit_24h":     (NAN, 0.0, NAN, NAN, NAN, 0.0, 24.0, 0.0),
}


@njit(cache=True)
def manage(o, h, l, a, x, cut, s, entry, stop, r_orig, be_at, lock, trail, tp, part_at, part_sh, keep, spread):
    """R of one trade and the minute it ended. a = entry minute, x = the list's exit minute, cut = time-exit minute."""
    risk = abs(entry - stop)
    d = o[a] - (entry - spread if s > 0 else entry)      # broker basis removed at the entry minute
    cur = stop; peak = 0.0; banked = 0.0; left = 1.0
    tp_px = entry + s * tp * risk if tp == tp else np.nan
    end = min(x, cut)
    for i in range(a, end):
        adv = (l[i] if s > 0 else h[i] + spread) - d
        fav = (h[i] if s > 0 else l[i] + spread) - d
        if cur != stop:
            if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
                px = cur; oi = o[i] - d
                if (s > 0 and oi < cur) or (s < 0 and oi + spread > cur):
                    px = oi if s > 0 else oi + spread
                return banked + left * s * (px - entry) / risk, i
        elif (s > 0 and adv <= stop) or (s < 0 and adv >= stop):
            return banked + left * r_orig, x
        if tp_px == tp_px and ((s > 0 and fav >= tp_px) or (s < 0 and fav <= tp_px)):
            return banked + left * tp, i
        pk = s * (fav - entry) / risk
        if pk > peak:
            peak = pk
        if part_at == part_at and left == 1.0 and peak >= part_at:
            banked += part_sh * part_at; left = 1.0 - part_sh
        if be_at == be_at and peak >= be_at:
            lk = entry + s * max(lock, keep * peak) * risk
            cur = max(cur, lk) if s > 0 else min(cur, lk)
            if trail == trail:
                tr = entry + s * (peak - trail) * risk
                cur = max(cur, tr) if s > 0 else min(cur, tr)
    if cut < x:                                           # time exit at the open of the cut minute
        px = (o[cut] - d) if s > 0 else (o[cut] - d + spread)
        return banked + left * s * (px - entry) / risk, cut
    return banked + left * r_orig, x


def score(t: pd.DataFrame, r: np.ndarray, end) -> dict:
    usd = r * t.risk_px.values * t.lot.values * 100.0
    s = pd.Series(usd, index=pd.DatetimeIndex(end)).sort_index(); eq = s.cumsum()
    yrs = pd.Series(usd, index=t.t_in.dt.year.values).groupby(level=0).sum()
    last = t.t_in >= t.t_in.max() - pd.Timedelta(days=365)
    cost2 = usd - 20.0 * t.lot.values                     # one more $0.20 an ounce
    return dict(trades=len(t), win=round(float((r > 0).mean()), 3), avg_win=round(float(r[r > 0].mean()), 2),
                avg_loss=round(float(r[r <= 0].mean()), 2), usd=round(float(usd.sum())), usd_cost2=round(float(cost2.sum())),
                max_dd=round(float((eq.cummax() - eq).max())), worst_year=round(float(yrs.min())),
                last12m=round(float(usd[last.values].sum())), first_half=round(float(usd[(t.t_in < "2021-07-01").values].sum())),
                second_half=round(float(usd[(t.t_in >= "2021-07-01").values].sum())))


def main(path, out_dir="/tmp/exits"):
    import live_gates as L
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True)
    t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1); res = {}
    off = np.abs(o[a] - np.where(s > 0, t.entry.values - SPREAD, t.entry.values))
    res["basis_check"] = dict(trades=len(t), median_gap=round(float(np.median(off)), 2), over_1usd=round(float((off > 1).mean()), 3))
    print("CHECK", res["basis_check"], flush=True)
    for vn, v in VARIANTS.items():
        rr = np.empty(len(t)); ee = np.empty(len(t), dtype="datetime64[ns]")
        for j in range(len(t)):
            cut = len(idx) if v[6] != v[6] else int(np.searchsorted(idx, t.t_in.values[j] + np.timedelta64(int(v[6] * 60), "m")))
            r, e = manage(o, h, l, int(a[j]), int(x[j]), min(cut, len(idx) - 1), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]),
                          float(t.r.iat[j]), *v[:6], v[7], SPREAD)
            rr[j] = r; ee[j] = idx[e] if e < x[j] else np.datetime64(t.t_out.iat[j])
        res[vn] = score(t, rr, ee)
        print("ROW", vn, json.dumps(res[vn]), flush=True)
        for name in sorted(t.name.unique()):
            k = (t.name == name).values
            print("SETUP", vn, name, round(float((rr[k] * t.risk_px.values[k] * t.lot.values[k] * 100).sum())))
    res["check_now_equals_list_usd"] = round(float(t.usd.sum()))
    (out / "exits-v21.json").write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
