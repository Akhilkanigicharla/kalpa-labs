"""A508: a standalone rebuild of the Gold Reaper *style* from public descriptions only, backtested and set against its
live record and against v1.8 (19 Dec 2026, Akhil: "so you are saying our gold bot is best ... not doing your work").

What is public about Gold Reaper (Profalgo, MQL5 product 111357, signal 2265877; read 19 Dec 2026):
  - seller: XAUUSD H1, breakouts of support/resistance on several timeframes, several strategies at once, pending
    orders, every trade has SL and TP, trailing SL and trailing TP, "Fake Breakout Filter", no grid/martingale.
  - tradingkernel.com strategy lab (independent test): 8 strategies, swing high/low breakout per strategy timeframe from
    H1 to D1, stop orders a few basis points inside the level, at most two levels armed per side, stops 6-13x the take
    profit, a trailing stop that locks profit, and a fake-out exit when the entry candle closes back through the level.
  - MQL5 blog 776719: strategies 1-3 daily levels, 4 on H4, 5-8 on H1.
  - live signal 2265877 (22 Oct 2024 - 18 Dec 2026): 970 trades, 72.16% won, 59.48% long, PF 2.01, about 7 trades a
    week, average hold 4 hours, average win $14.87 vs average loss $19.20, relative DD 16.89% (balance).
Its code, settings files and demo were NOT downloaded, run or decompiled (MQL5 Market terms). The unknown numbers (swing
size, take-profit and stop distances, trail) are a small fixed grid from the descriptions; walk-forward picks per year.

Model: OANDA 1-minute prices on the server clock, 0.20 spread, news/rollover gate; 6 strategies (H1, H4, D1 bars x
swing confirmation 3 and 6 bars, i.e. 2 and 4 on D1); each arms its 2 newest unbroken swing highs above and lows
below price after every bar close, buys/sells stop 2 bp inside the level, one open trade per strategy. Exit: hard stop
m x tp from entry, trail starts at +tp and stays 0.5 tp behind the best price (or a fixed tp target), fake-out exit at
the next minute after the entry H1 candle closes back through the level, 72 h time limit.
Usage (from 07-trading): python3 research/gr_style_rebuild.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

SP = BB.SP
LIVE_FROM, LIVE_NAME = "2024-10-22 15:44", "Gold Reaper live signal 2265877"
LIVE = dict(trades=970, win=0.7216, long_share=0.5948, pf=2.01, trades_per_week=7, avg_hold_h=4.0, avg_win_usd=14.87,
            avg_loss_usd=-19.20, rel_dd_balance_pct=16.89, growth_pct=345.55, weeks=112)
STRATS = (("1h", 3), ("1h", 6), ("4h", 3), ("4h", 6), ("1D", 2), ("1D", 4))
INSIDE = 0.0002
MAX_HOLD_MIN = 72 * 60


def bars(m: pd.DataFrame, tf: str) -> pd.DataFrame:
    b = m.resample(tf, label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last")).dropna()
    return b


def h1_atr(m: pd.DataFrame) -> pd.Series:
    b = bars(m, "1h"); pc = b.close.shift()
    tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    a = tr.rolling(14).mean(); a.index = a.index + pd.Timedelta("1h")          # known once the hour has closed
    return a


def strategy(k: BB.Mkt, m: pd.DataFrame, atr: pd.Series, tf: str, n: int, tp_atr: float, stop_mult: float, mode: str) -> pd.DataFrame:
    b = bars(m, tf); dt = pd.Timedelta(tf if tf != "1D" else "1D")
    hi, lo, cl = b.high.values, b.low.values, b.close.values; start = b.index
    idx = k.idx.values; atr_at = atr.reindex(k.idx, method="ffill").values
    hour_end = np.searchsorted(idx, (k.idx.floor("h") + pd.Timedelta("1h")).values, "left") - 1   # last minute of each server hour
    act_hi, act_lo = [], []                                             # [level, formed_at_bar]
    rows = []; busy_until = -1; name = f"GR {tf} n{n}"
    for t in range(len(b) - 1):
        # pivot at bar t-n is confirmed when bar t closes
        p = t - n
        if p >= n:
            if hi[p] == hi[p - n:p + n + 1].max() and (hi[p] > hi[p - n:p]).all():
                act_hi.append(hi[p])
            if lo[p] == lo[p - n:p + n + 1].min() and (lo[p] < lo[p - n:p]).all():
                act_lo.append(lo[p])
        act_hi = [v for v in act_hi if v > hi[t]]                          # broken levels are gone
        act_lo = [v for v in act_lo if v < lo[t]]
        armed_up = [v for v in act_hi[-2:] if v > cl[t]]; armed_dn = [v for v in act_lo[-2:] if v < cl[t]]
        if not armed_up and not armed_dn:
            continue
        a = int(np.searchsorted(idx, (start[t] + dt).to_datetime64(), "left")); z = int(np.searchsorted(idx, (start[t + 1] + dt).to_datetime64(), "left"))
        a = max(a, busy_until + 1)
        if z <= a:
            continue
        best = None
        for lv in armed_up:
            trig = lv * (1 - INSIDE); f = np.flatnonzero(k.h[a:z] + SP >= trig)
            if len(f) and (best is None or f[0] < best[0]):
                best = (f[0], 1, lv, trig)
        for lv in armed_dn:
            trig = lv * (1 + INSIDE); f = np.flatnonzero(k.l[a:z] <= trig)
            if len(f) and (best is None or f[0] < best[0]):
                best = (f[0], -1, lv, trig)
        if best is None:
            continue
        f, s, lv, trig = best; i = a + int(f)
        if k.closed[i] or not atr_at[i] == atr_at[i]:
            continue
        entry = max(trig, k.o[i] + SP) if s > 0 else min(trig, k.o[i])
        tpd = tp_atr * atr_at[i]; stop = entry - s * stop_mult * tpd
        risk = stop_mult * tpd
        if risk < N.MIN_RISK:
            continue
        x = min(i + MAX_HOLD_MIN, k.n - 2)
        if mode == "trail":
            tp = np.nan; be_at = 1.0 / stop_mult; trail = 0.5 / stop_mult; lock = 0.02
        else:
            tp = entry + s * tpd; be_at = np.nan; trail = np.nan; lock = 0.0
        ex, j = BB._sim(k.o, k.h, k.l, k.c, k.mins, int(i), int(s), float(entry), float(stop), float(tp), int(x),
                        float(be_at), float(trail), float(lv), float(SP), float(lock), int(hour_end[i]))
        rows.append(dict(t_in=k.idx[i], t_out=k.idx[int(j)], side=s, entry=entry, stop=stop, r=(ex - entry) * s / risk, risk=risk, name=name))
        if lv in act_hi: act_hi.remove(lv)
        if lv in act_lo: act_lo.remove(lv)
        busy_until = int(j)
    return pd.DataFrame(rows)


VARIANTS = {
    "tp 0.5 ATR(H1), stop 6x, trail": (0.5, 6.0, "trail"),
    "tp 0.5 ATR(H1), stop 10x, trail": (0.5, 10.0, "trail"),
    "tp 1.0 ATR(H1), stop 6x, trail": (1.0, 6.0, "trail"),
    "tp 1.0 ATR(H1), stop 10x, trail": (1.0, 10.0, "trail"),
    "tp 0.5 ATR(H1), stop 6x, fixed tp": (0.5, 6.0, "fixed"),
    "tp 1.0 ATR(H1), stop 6x, fixed tp": (1.0, 6.0, "fixed"),
}


def live_like(t: pd.DataFrame, acct: pd.DataFrame) -> dict:
    """The rebuild's stats in the live signal's own window, in the units the signal page uses."""
    d = acct[(acct.skip == "") & (acct.t_in >= LIVE_FROM)]
    if not len(d):
        return dict(trades=0)
    weeks = (d.t_in.max() - pd.Timestamp(LIVE_FROM)).days / 7
    w, l = d.usd[d.usd > 0].sum(), -d.usd[d.usd <= 0].sum()
    s = d.sort_values("t_out"); bal = 10_000 + s.usd.cumsum(); peak = bal.cummax()
    return dict(trades=int(len(d)), win=round(float((d.usd > 0).mean()), 3), long_share=round(float((d.side > 0).mean()), 3) if "side" in d else None,
                pf=round(float(w / l), 2) if l > 0 else None, trades_per_week=round(len(d) / weeks, 1),
                avg_hold_h=round(float((d.t_out - d.t_in).dt.total_seconds().mean() / 3600), 1),
                usd=round(float(d.usd.sum()), 0), max_dd_usd=round(float((peak - bal).max()), 0),
                max_dd_pct=round(float(((peak - bal) / peak).max() * 100), 1))


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    k = BB.Mkt(m, closed); atr = h1_atr(m)
    res = {"data_end": str(m.index.max()), "live_record": LIVE, "variants": {}}
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"])
    v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18s = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))
    base = BB.bot_report("v1.8", v18); res["v1.8"] = base
    res["v1.8 in live window"] = live_like(v18s, LA.account_fixed(v18s))
    print("LIVEWIN v1.8", res["v1.8 in live window"], flush=True)
    lists = {}
    for v, (tpa, sm, mode) in VARIANTS.items():
        t = pd.concat([strategy(k, m, atr, tf, n, tpa, sm, mode) for tf, n in STRATS], ignore_index=True).sort_values("t_in").reset_index(drop=True)
        lists[v] = t
        info = dict(r_stats=BB.rstats(t), per_strategy={nm: BB.rstats(g) for nm, g in t.groupby("name")})
        tt = t.assign(w=1.0, setup=-3); tt = tt[tt.t_in.dt.year >= 2016]
        info["account"] = BB.bot_report(f"GR-style {v}", tt)
        info["live_window"] = live_like(tt, LA.account_fixed(tt))
        res["variants"][v] = info
        print("VAR", v, info["r_stats"], flush=True); print("LIVEWIN", v, info["live_window"], flush=True)
    wf, picks = BB.walk_forward(lists)
    res["walk_forward_picks"] = picks; res["walk_forward"] = BB.rstats(wf)
    wft = wf.assign(w=1.0, setup=-3)
    res["walk_forward_account"] = BB.bot_report("GR-style walk-forward", wft)
    res["walk_forward_live_window"] = live_like(wft, LA.account_fixed(wft))
    print("WF", res["walk_forward"], picks, flush=True); print("LIVEWIN WF", res["walk_forward_live_window"], flush=True)
    if res["walk_forward"].get("trades", 0) >= 200:
        res["null_test"] = BB.null_test(k, wf, runs=50); print("NULL", res["null_test"], flush=True)
    for w in (0.5, 1.0):
        r = BB.bot_report(f"v1.8 + GR-style w{w}", BB.with_bot(v18, wf, w, "GR-style")); r["verdict"] = BB.verdict(base, r)
        res[f"v1.8 + GR-style weight {w}"] = r; print("VERDICT GR-style", w, r["verdict"], flush=True)
    (out / "gr-style-rebuild-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    wf.round(4).to_csv(out / "gr-style-walkforward-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
