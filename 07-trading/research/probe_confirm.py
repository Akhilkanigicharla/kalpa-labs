"""A364 Test A: Akhil's probe-scalp confirmation (keep / cut / add) on the bot's own 21-year trades.

Pass rules: research/validation/probe-scalp-test-2026-12-04.md (section 0, written before results).
Baseline = the 21-year harness trades exactly as A362 uses them (btc_test.trades, r net of cost, weight w).
A variant changes a trade only when its probes decide something before the trade closed:
  cut  -> the main trade closes at that minute's close (mark-to-market in R, cost charged);
  add  -> a 0.5x-risk second position from that minute with the main trade's stop and target levels.
The research trades carry R only, so the stop distance is rebuilt as in ea_mix_backtest.stop_dist (ATR rule per
strategy) and the entry is the M1 open at the entry minute. Minute data: HistData M1, UTC; trade times are
broker server time (New York + 7 h) and are converted with winner_anatomy.srv_to_utc.
Usage: python3 research/probe_confirm.py /path/xauusd_M1.parquet /tmp/wa21_1x.pkl. Research only."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
from winner_anatomy import srv_to_utc  # noqa: E402

COST = 0.40
SPLIT = pd.Timestamp("2018-01-01")
MAX_PROBE = pd.Timedelta("6h")
VARIANTS = {   # name: (bar minutes, probe size in R, real probes?, cut?, add?)
    "A1 M1 probes 0.15R, cut": (1, 0.15, False, True, False),
    "A2 M5 probes 0.25R, cut": (5, 0.25, False, True, False),
    "A3 A2 with real probes (0.25x risk)": (5, 0.25, True, True, False),
    "A4 M5 probes 0.25R, add 0.5x on 2 wins": (5, 0.25, False, False, True),
    "A5 cut + add": (5, 0.25, False, True, True),
}


def atr(d: pd.DataFrame, n=14) -> pd.Series:
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean().shift()          # known at the next bar's open


def stop_dist(strategy: str, t_in, atrs) -> float:
    tf = strategy.split()[-1]
    tf = tf if tf in atrs else "1h"
    a = atrs[tf].asof(t_in)
    k = 1.0 if "fresh_v" in strategy else 1.2 if "qm" in strategy else 0.6 if "EMA9" in strategy else 0.75
    return float(k * a)


def probes(hi, lo, cl, side, p, need=2, n=3):
    """Back-to-back probes from bar 0. Returns (index of decision bar, 'cut'|'add'|None)."""
    wins = losses = 0
    ref = None
    i = 0
    start_px = None
    while i < len(hi) and wins + losses < n:
        if start_px is None:
            start_px = cl[i - 1] if i > 0 else ref_open[0]
        up, dn = start_px + p, start_px - p
        tgt, stp = (up, dn) if side > 0 else (dn, up)
        hit_s = lo[i] <= stp if side > 0 else hi[i] >= stp
        hit_t = hi[i] >= tgt if side > 0 else lo[i] <= tgt
        if hit_s or hit_t:
            if hit_s:
                losses += 1
            else:
                wins += 1
            start_px = cl[i]
            if losses >= need:
                return i, "cut", wins, losses
            if wins >= need:
                return i, "add", wins, losses
        i += 1
    return None, None, wins, losses


ref_open = [0.0]


def main(m1_path: str, pkl: str) -> int:
    t = pickle.loads(Path(pkl).read_bytes())
    t = t[0] if isinstance(t, tuple) else t
    t = t.sort_values(["t_in", "strategy"], kind="mergesort").reset_index(drop=True)
    import long_history_test as L
    h = L.gold()
    atrs = {"1h": atr(h), "2h": atr(h.resample("2h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()),
            "4h": atr(h.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna())}
    m = pd.read_parquet(m1_path, columns=["time_utc", "open", "high", "low", "close"])
    m = m.set_index(pd.DatetimeIndex(m.pop("time_utc")).tz_convert("UTC").tz_localize(None)).sort_index()
    m = m[~m.index.duplicated()]
    m5 = m.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    frames = {1: m, 5: m5}
    t["u_in"], t["u_out"] = srv_to_utc(t.t_in), srv_to_utc(t.t_out)
    t = t[(t.u_in >= m.index[0] + pd.Timedelta("1d")) & (t.u_out <= m.index[-1])].reset_index(drop=True)
    t["sd"] = [stop_dist(s, ti, atrs) for s, ti in zip(t.strategy, t.t_in)]
    t = t[np.isfinite(t.sd) & (t.sd > 0)].reset_index(drop=True)
    t["half"] = np.where(t.u_in < SPLIT, "2009-2017", "2018-2026")
    res = {"baseline": summary(t, "r", "r")}
    print("baseline", res["baseline"], flush=True)
    for name, (bm, f, real, cut, add) in VARIANTS.items():
        d = frames[bm]
        r1, r2 = [], []
        for row in t.itertuples():
            i0 = d.index.searchsorted(row.u_in)
            i1 = d.index.searchsorted(min(row.u_out, row.u_in + MAX_PROBE))
            seg = d.iloc[i0:i1]
            base, base2 = row.r, row.r - COST / row.sd
            if len(seg) < 2:
                r1.append(base); r2.append(base2); continue
            entry = float(seg.open.iloc[0])
            ref_open[0] = entry
            p = f * row.sd
            k, what, w, l = probes(seg.high.values, seg.low.values, seg.close.values, row.side, p)
            extra = extra2 = 0.0
            if real:
                n = w + l
                pr = (w * (p - COST) + l * (-p - COST)) / p * 0.25
                pr2 = (w * (p - 2 * COST) + l * (-p - 2 * COST)) / p * 0.25
                extra, extra2 = pr, pr2
            new, new2 = base, base2
            if what == "cut" and cut:
                px = float(seg.close.iloc[k])
                new = row.side * (px - entry) / row.sd - COST / row.sd
                new2 = new - COST / row.sd
            elif what == "add" and add:
                pa = float(seg.close.iloc[k])
                stop = entry - row.side * row.sd
                exit_px = entry + row.side * (row.r + COST / row.sd) * row.sd
                risk_a = abs(pa - stop)
                if risk_a > 0 and row.side * (pa - stop) > 0:
                    ra = (row.side * (exit_px - pa) - COST) / risk_a
                    new, new2 = base + 0.5 * ra, base2 + 0.5 * (ra - COST / risk_a)
            r1.append(new + extra); r2.append(new2 + extra2)
        t["v"], t["v2"] = r1, r2
        t["b2"] = t.r - COST / t.sd
        s = summary(t, "v", "v2")
        b = res["baseline"]
        s["pass"] = bool(all(s["avg_r_" + hlf] - b["avg_r_" + hlf] >= 0.02 for hlf in ("2009-2017", "2018-2026"))
                         and s["worst_drop_r"] >= b["worst_drop_r"] * 1.10
                         and s["avg_r_2x_cost"] > float(t.b2.mean()))
        res[name] = s
        print(name, s, flush=True)
    res["baseline"]["avg_r_2x_cost"] = round(float((t.r - COST / t.sd).mean()), 4)
    out = HERE.parent / "reports" / "probe-confirm-2026-12-04.json"
    out.write_text(json.dumps(res, indent=1))
    return 0


def summary(t, col, col2):
    eq = (t[col] * t.w).cumsum().values
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    out = dict(trades=int(len(t)), win_pct=round(float((t[col] > 0.05).mean() * 100), 1),
               avg_r=round(float(t[col].mean()), 4), total_weighted_r=round(float((t[col] * t.w).sum()), 1),
               worst_drop_r=round(dd, 1), avg_r_2x_cost=round(float(t[col2].mean()), 4) if col2 != "r" else None)
    for hlf, g in t.groupby("half"):
        out["avg_r_" + hlf] = round(float(g[col].mean()), 4)
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
