"""A495: v1.5 with quicker profit-taking and without the one-at-a-time rule (17 Dec 2026).

Asked by Akhil after the 16 Dec sell came close to its target and was closed by its 24-hour timer at a loss: "I like
shorter wins rather than swing trade". Same entries as the v1.5 replay (research/brain_all.py walk-forward, 2016 on),
different exits, with and without the A438 rule (one lower-timeframe trade open at a time).

Exits are replayed on OANDA 1-minute prices from the entry to the trade's original exit time; if no new exit level is
reached, the trade ends exactly as the research list says (so "v1.5 now" is the list itself). Cost: 0.20 per oz on
entry (already in the lists) and on every exit. Inside a minute the stop is checked before the target.
Usage (from 07-trading): python3 research/quick_exits_v15.py /tmp/oanda_m1.parquet
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_all as B  # noqa: E402

V = HERE / "validation"
SPREAD, RISK_USD, FIRST = 0.20, 30.0, 2016
LOWER = {"Donchian H1": 0.5, "Donchian M30": 0.35, "Pullback M15": 0.25, "Pullback M5": 0.125}   # v1.4/v1.5 weights
LOWER_SRC = {"Donchian H1": "Donchian H1 (H4 trend, Asia/London)", "Donchian M30": "Donchian M30 (H4 trend, Asia/London)",
             "Pullback M15": "X 15min entry, H4 exit", "Pullback M5": "X 5min entry, H4 exit"}
LOWER_NAMES = set(LOWER) | {"EMT M5"}
# name: (break-even at R, lock R, trail R, take profit R, partial at R, partial share)
VARIANTS = {
    "v15_now":           (np.nan, 0.0, np.nan, np.nan, np.nan, 0.0),
    "breakeven_0.5R":    (0.5, 0.05, np.nan, np.nan, np.nan, 0.0),
    "half_at_0.5R_be":   (0.5, 0.0, np.nan, np.nan, 0.5, 0.5),
    "tp_1R_be":          (0.5, 0.05, np.nan, 1.0, np.nan, 0.0),
    "tp_0.5R":           (np.nan, 0.0, np.nan, 0.5, np.nan, 0.0),
    "trail_0.5R":        (0.5, 0.1, 0.5, np.nan, np.nan, 0.0),
}


@njit(cache=True)
def _manage(o, h, l, a, x, s, entry, stop, r_orig, be_at, lock, trail, tp, part_at, part_sh, spread):
    """OANDA prices are shifted so the entry minute's open matches the list's entry (broker basis removed)."""
    """R of one trade and the minute it ended; x = original exit minute (exclusive of new checks)."""
    risk = abs(entry - stop)
    d = o[a] - (entry - spread if s > 0 else entry)
    cur = stop; peak = 0.0; banked = 0.0; left = 1.0
    tp_px = entry + s * tp * risk if tp == tp else np.nan
    for i in range(a, x):
        adv = (l[i] if s > 0 else h[i] + spread) - d
        fav = (h[i] if s > 0 else l[i] + spread) - d
        if cur != stop:                                   # only a moved stop is ours; the original stop is in r_orig
            if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
                px = cur
                oi = o[i] - d
                if (s > 0 and oi < cur) or (s < 0 and oi + spread > cur):
                    px = oi if s > 0 else oi + spread
                return banked + left * s * (px - entry) / risk, i
        else:
            if (s > 0 and adv <= stop) or (s < 0 and adv >= stop):
                return banked + left * r_orig, x             # the original stop: the list already has it
        if tp_px == tp_px and ((s > 0 and fav >= tp_px) or (s < 0 and fav <= tp_px)):
            return banked + left * tp, i
        pk = s * (fav - entry) / risk
        if pk > peak:
            peak = pk
        if part_at == part_at and left == 1.0 and peak >= part_at:
            banked += part_sh * part_at; left = 1.0 - part_sh
        if be_at == be_at and peak >= be_at:
            lk = entry + s * lock * risk
            cur = max(cur, lk) if s > 0 else min(cur, lk)
            if trail == trail:
                tr = entry + s * (peak - trail) * risk
                cur = max(cur, tr) if s > 0 else min(cur, tr)
    return banked + left * r_orig, x


def lower_trades() -> pd.DataFrame:
    t = pd.read_csv(V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    out = []
    for name, src in LOWER_SRC.items():
        d = t[t.strategy == src][["t_in", "t_out", "side", "entry", "stop", "r"]].assign(name=name, w=LOWER[name], setup=-1)
        out.append(d)
    return pd.concat(out, ignore_index=True)


def v15_entries(m: pd.DataFrame) -> pd.DataFrame:
    """The v1.5 trade list: brain setups with the walk-forward brain (blocks News drift and EMT), VWAP fail off,
    plus the four tree-gated lower-timeframe members (their own gate is not replayed here)."""
    f = B.m5(m); t = B.trades(); x = B.features(f, t); good = x.notna().all(axis=1) & (t.t_in >= f.index[600])
    t, x = t[good].reset_index(drop=True), x[good].reset_index(drop=True)
    t = B.walk_forward(t, B.design(x, t.setup))
    t = t[(t.setup != 32) & ((t.keep_median == 1) | ~t.setup.isin([22, 29]))]
    t = pd.concat([t[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]], lower_trades()], ignore_index=True)
    t = t[t.t_in.dt.year >= FIRST].sort_values("t_in").reset_index(drop=True)
    return t


def lots(risk_px: float, budget: float) -> float:
    lot = np.floor(budget / (risk_px * 100.0) * 100.0) / 100.0
    return lot if lot >= 0.01 else (0.01 if risk_px <= 1.5 * budget else 0.0)


def one_at_a_time(t: pd.DataFrame, end_col: str) -> np.ndarray:
    keep = np.ones(len(t), bool); busy_until = pd.Timestamp.min
    for j in range(len(t)):
        if t.name.iat[j] not in LOWER_NAMES or not t.taken.iat[j]:
            continue
        if t.t_in.iat[j] < busy_until:
            keep[j] = False; continue
        busy_until = t[end_col].iat[j]
    return keep


def score(d: pd.DataFrame, col: str) -> dict:
    d = d[d.taken]
    if not len(d):
        return dict(trades=0)
    usd = d[col] * d.risk_px * d.lot * 100.0; end = d["end_" + col[2:]]
    s = pd.Series(usd.values, index=end.values).sort_index(); eq = s.cumsum(); day = s.groupby(s.index.normalize()).sum()
    r = d[col]
    return dict(trades=int(len(d)), per_week=round(len(d) / ((d.t_in.max() - d.t_in.min()).days / 7), 1), win=round(float((r > 0).mean()), 3),
                avg_win=round(float(r[r > 0].mean()), 3), avg_loss=round(float(r[r <= 0].mean()), 3), total_r=round(float((r * d.w).sum()), 1),
                usd=round(float(usd.sum()), 0), max_dd=round(float((eq.cummax() - eq).max()), 0), worst_day=round(float(day.min()), 0),
                days_over_2pct=int((day >= 200).sum()))


def today_check(m: pd.DataFrame) -> list:
    """The three demo trades of 14-17 Dec (terminal journal times, taken as UTC) on OANDA prices."""
    from winner_anatomy import utc_to_srv
    rows = []
    for t_in, t_out, s, entry, sl, tp in (("2026-12-14 11:00", "2026-12-15 11:00", -1, 3680.58, 3721.25, 3616.83),
                                          ("2026-12-16 09:00", "2026-12-17 09:00", -1, 3665.76, 3696.25, 3609.78),
                                          ("2026-12-17 02:35", "2026-12-17 02:49", -1, 3678.15, 3684.87, 3677.38)):
        a, b = utc_to_srv(pd.DatetimeIndex([t_in, t_out]))
        seg = m[(m.index >= a) & (m.index < b)]
        if not len(seg):
            rows.append(dict(t_in=t_in, note="no OANDA prices for this window yet")); continue
        best = seg.low.min() if s < 0 else seg.high.max(); when = seg.low.idxmin() if s < 0 else seg.high.idxmax()
        risk = abs(entry - sl); r_best = s * (best - entry) / risk
        rows.append(dict(t_in=t_in, entry=entry, sl=sl, tp=tp, tp_r=round(s * (tp - entry) / risk, 2), best_price=round(float(best), 2),
                         best_r=round(float(r_best), 2), best_at_server=str(when), usd_left_to_tp_per_oz=round(float(s * (best - tp)), 2),
                         last_price=round(float(seg.close.iloc[-1]), 2), oanda_last_bar=str(m.index[-1])))
    return rows


def main(path, out_dir=None):
    import live_gates as L
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values
    print("TODAY", json.dumps(today_check(m), indent=1), flush=True)
    t = v15_entries(m)
    t["risk_px"] = (t.entry - t.stop).abs(); t["lot"] = [lots(r, RISK_USD * w) for r, w in zip(t.risk_px, t.w)]; t["taken"] = t.lot > 0
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side == "buy", 1, -1)
    for vn, v in VARIANTS.items():
        rr, ee = np.empty(len(t)), np.empty(len(t), dtype="datetime64[ns]")
        for j in range(len(t)):
            r, e = _manage(o, h, l, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]), float(t.r.iat[j]), *v, SPREAD)
            rr[j] = r; ee[j] = idx[e] if e < x[j] else np.datetime64(t.t_out.iat[j])
        t["r_" + vn] = rr; t["end_" + vn] = ee
    off = o[a] - np.where(s > 0, t.entry.values - SPREAD, t.entry.values)
    res = {"check_v15_now_equals_list": round(float((t.r_v15_now - t.r).abs().max()), 6),
           "basis_offset_usd": dict(median=round(float(np.median(np.abs(off))), 2), over_1usd=round(float((np.abs(off) > 1).mean()), 3))}
    print("CHECK", res)
    keys = ["trades", "per_week", "win", "avg_win", "avg_loss", "total_r", "usd", "max_dd", "worst_day", "days_over_2pct"]
    print("KEYS", keys)
    for vn in VARIANTS:
        cap = t[one_at_a_time(t, "end_" + vn)]
        res[vn] = {"one_at_a_time": score(cap, "r_" + vn), "no_cap": score(t, "r_" + vn)}
        for k, d in res[vn].items():
            print("ROW", vn, k, [d.get(q) for q in keys])
        for y in range(FIRST, 2027):
            print("YEAR", vn, y, [score(t[t.t_in.dt.year == y], "r_" + vn).get(q) for q in ("trades", "usd", "max_dd")],
                  [score(cap[cap.t_in.dt.year == y], "r_" + vn).get(q) for q in ("trades", "usd", "max_dd")])
    for name in t.name.unique():
        d = t[t.name == name]
        print("SETUP", name, {vn: [score(d, "r_" + vn).get(q) for q in ("trades", "win", "total_r", "usd")] for vn in VARIANTS})
    (out / "quick-exits-v15-2026-12-17.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
