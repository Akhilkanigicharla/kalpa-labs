"""A510: rebuild of Gold Reaper from its PUBLIC live trades (A509 findings), calibrated to match its live trades and
then tested on the years before it went live (2009 - 21 Oct 2024), which the calibration never saw.

A509 findings (research/validation/gr-infer-run.log, run 50446358935), all from its 971 public trades vs OANDA prices:
  - its trade clock is our server clock (97% of entry prices inside the matching 1-minute bar);
  - 96% of entries cross the price in the entry minute (stop orders); 85% sit within 8 bp of a level touched for the
    first time since the last bar close: highs/lows of the last 48 or 96 H1 bars, 30 H4 bars, 2/5/10/20 days, with the
    order a few bp before the level (median -1.5 to -4 bp);
  - target ~0.33% of price at close; stop on losing stop-outs ~0.51%; winners closed by stop locked a median +0.034%;
  - 94% of exits with no SL/TP shown follow an M15 close back through the entry price.
Model: 7 strategies (H1 48, H1 96, H4 30, D1 2, D1 5, D1 10, D1 20), each one trade at a time; stop order `inside` bp
before the level, only if price was on our side at the bar close and the window opens on our side; target tp%,
stop sl%, after +trig% the stop goes to +0.033% and then trails trig% behind the best price; fake-out exit at the next
minute after an M15 close back through entry (first M15 close only, or every M15 close); 72 h limit.
Calibration (live weeks, 22 Oct 2024 - 11 Dec 2026): pick the variant whose trades best MATCH the live trades (same
side, entry within 3 minutes; F1 score), not the one that makes most money. Then test 2009 - 21 Oct 2024 out of sample.
Usage (from 07-trading): python3 research/gr_rebuild2.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import gr_infer as GI  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

SP = BB.SP
LIVE_FROM = pd.Timestamp("2024-10-22 15:44")
FAMS = (("1h", 48), ("1h", 96), ("4h", 30), ("1D", 2), ("1D", 5), ("1D", 10), ("1D", 20))
LOCK_PCT = 0.033
MAX_HOLD = 72 * 60
GRID = dict(inside_bp=(2.0, 4.0), tp_pct=(0.30, 0.35), sl_pct=(0.5, 0.7), fo=("first", "every"), trig_pct=(0.10, 0.15))


def strat(k: BB.Mkt, b: pd.DataFrame, rule: str, n: int, p: dict, lo_t, hi_t) -> pd.DataFrame:
    dt = pd.Timedelta(rule); hh = b.high.rolling(n).max().values; ll = b.low.rolling(n).min().values; cl = b.close.values
    ends = (b.index + dt).values; idx = k.idx.values
    t0 = np.searchsorted(ends, np.datetime64(lo_t), "left"); t1 = np.searchsorted(ends, np.datetime64(hi_t), "right")
    rows = []; busy = -1; name = f"GR2 {rule} {n}"; ins = p["inside_bp"] / 1e4
    for t in range(max(t0, n), min(t1, len(b) - 1)):
        a = int(np.searchsorted(idx, ends[t], "left")); z = int(np.searchsorted(idx, ends[t + 1], "left"))
        a = max(a, busy + 1)
        if z - a < 1 or a >= k.n - 2:
            continue
        up = hh[t] * (1 - ins); dn = ll[t] * (1 + ins)
        cand = []
        if cl[t] < up and k.o[a] + SP < up:
            f = np.flatnonzero(k.h[a:z] + SP >= up)
            if len(f): cand.append((f[0], 1, up))
        if cl[t] > dn and k.o[a] > dn:
            f = np.flatnonzero(k.l[a:z] <= dn)
            if len(f): cand.append((f[0], -1, dn))
        if not cand:
            continue
        f, s, trig = min(cand); i = a + int(f)
        if k.closed[i]:
            continue
        entry = max(trig, k.o[i] + SP) if s > 0 else min(trig, k.o[i])
        risk = entry * p["sl_pct"] / 100.0
        if risk < N.MIN_RISK:
            continue
        stop = entry - s * risk; tp = entry + s * entry * p["tp_pct"] / 100.0
        x = min(i + MAX_HOLD, k.n - 2)
        if p["fo"] == "first":
            fo_j = int(i + np.flatnonzero(k.mins[i:min(i + 16, x)] % 15 == 14)[0]) if (k.mins[i:min(i + 16, x)] % 15 == 14).any() else -1
            if fo_j < 0:
                fo_j = i
        else:
            fo_j = -2
        be = p["trig_pct"] / p["sl_pct"]; lock = LOCK_PCT / p["sl_pct"]
        ex, j = BB._sim(k.o, k.h, k.l, k.c, k.mins, int(i), int(s), float(entry), float(stop), float(tp), int(x),
                        float(be), float(be), float(entry), float(SP), float(lock), int(fo_j))
        rows.append(dict(t_in=k.idx[i], t_out=k.idx[int(j)], side=s, entry=entry, stop=stop, r=(ex - entry) * s / risk, risk=risk,
                         move=(ex - entry) * s, name=name))
        busy = int(j)
    return pd.DataFrame(rows)


def run(k, bars, p, lo_t, hi_t) -> pd.DataFrame:
    parts = [strat(k, bars[rule], rule, n, p, lo_t, hi_t) for rule, n in FAMS]
    parts = [x for x in parts if len(x)]
    return pd.concat(parts, ignore_index=True).sort_values("t_in").reset_index(drop=True) if parts else pd.DataFrame()


def match(rb: pd.DataFrame, live: pd.DataFrame, tol_min: int = 3) -> dict:
    """Same side, entry within tol minutes. Recall over live trades, precision over rebuild trades."""
    def hits(a, b):
        out = np.zeros(len(a), bool)
        for s in (1, -1):
            ai = np.flatnonzero(a.side.values == s); bt = np.sort(b.t_in.values[b.side.values == s])
            if not len(ai) or not len(bt):
                continue
            ta = a.t_in.values[ai]; k = np.searchsorted(bt, ta)
            d1 = np.abs(ta - bt[np.clip(k, 0, len(bt) - 1)]); d0 = np.abs(ta - bt[np.clip(k - 1, 0, len(bt) - 1)])
            out[ai] = np.minimum(d0, d1) <= np.timedelta64(tol_min, "m")
        return out
    if not len(rb):
        return dict(recall=0.0, precision=0.0, f1=0.0)
    rec = float(hits(live, rb).mean()); pre = float(hits(rb, live).mean())
    return dict(recall=round(rec, 3), precision=round(pre, 3), f1=round(2 * rec * pre / (rec + pre), 3) if rec + pre > 0 else 0.0)


def shape(t: pd.DataFrame, weeks: float) -> dict:
    if not len(t):
        return dict(trades=0)
    mv = t.move; mvs = mv - BB.STRESS
    pf = lambda x: round(float(x[x > 0].sum() / -x[x < 0].sum()), 3) if (x < 0).any() else None
    return dict(trades=int(len(t)), per_week=round(len(t) / weeks, 1), win=round(float((mv > 0).mean()), 3), long=round(float((t.side > 0).mean()), 3),
                hold_h_mean=round(float((t.t_out - t.t_in).dt.total_seconds().mean() / 3600), 2),
                hold_min_median=round(float((t.t_out - t.t_in).dt.total_seconds().median() / 60), 1),
                move_pf=pf(mv), move_pf_double_cost=pf(mvs), avg_move_pct=round(float((mv / t.entry * 100).mean()), 4),
                r=round(float(t.r.mean()), 3))


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    end = m.index.max(); print("DATA", m.index.min(), end, flush=True)
    k = BB.Mkt(m, closed); bars = {r: GI.tf_bars(m, r) for r in ("1h", "4h", "1D")}
    gr = GI.trades(); gr = gr[(gr["Open Date"] >= LIVE_FROM) & (gr["Open Date"] <= end)].copy()
    gr["t_in"] = gr["Open Date"].dt.floor("min"); gr["side"] = gr.s
    gr["move"] = (gr.Close - gr.Open) * gr.s; gr["entry"] = gr.Open; gr["t_out"] = gr["Close date"]; gr["r"] = np.nan
    weeks_live = (end - LIVE_FROM).days / 7
    res = {"data_end": str(end), "gold_reaper_live": shape(gr, weeks_live), "calibration": {}}
    print("LIVE GR", res["gold_reaper_live"], flush=True)
    best, best_f1 = None, -1
    for vals in itertools.product(*GRID.values()):
        p = dict(zip(GRID.keys(), vals)); key = ", ".join(f"{a}={b}" for a, b in p.items())
        rb = run(k, bars, p, LIVE_FROM, end); mt = match(rb, gr)
        res["calibration"][key] = dict(match=mt, shape=shape(rb, weeks_live)); print("CAL", key, mt, res["calibration"][key]["shape"], flush=True)
        if mt["f1"] > best_f1:
            best, best_f1 = p, mt["f1"]
    res["chosen"] = best; print("CHOSEN", best, best_f1, flush=True)
    full = run(k, bars, best, m.index[0] + pd.Timedelta(days=40), end)
    pre = full[full.t_in < LIVE_FROM]; live = full[full.t_in >= LIVE_FROM]
    weeks_pre = (LIVE_FROM - full.t_in.min()).days / 7
    res["live_window_rebuild"] = shape(live, weeks_live); res["live_window_match"] = match(live, gr)
    res["out_of_sample_2009_2024"] = shape(pre, weeks_pre)
    res["oos_by_year"] = {int(y): shape(g, 52) for y, g in pre.groupby(pre.t_in.dt.year)}
    res["per_strategy_oos"] = {n: shape(g, weeks_pre) for n, g in pre.groupby("name")}
    res["per_strategy_live"] = {n: dict(shape=shape(g, weeks_live)) for n, g in live.groupby("name")}
    for kk in ("live_window_rebuild", "live_window_match", "out_of_sample_2009_2024"):
        print(kk.upper(), res[kk], flush=True)
    for y, v in res["oos_by_year"].items():
        print("YEAR", y, v, flush=True)
    for n_, v in res["per_strategy_oos"].items():
        print("STRAT_OOS", n_, v, flush=True)
    # account view: fixed $10K, 0.30% risk a trade like v1.8, vs v1.8 on the same dates
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    g = full[full.t_in.dt.year >= 2016].assign(w=1.0, setup=-4)
    for nm, lst in (("v1.8", v18), ("GR rebuild", g)):
        a = LA.account_fixed(lst.sort_values("t_in").reset_index(drop=True)); d = a[a.skip == ""]
        rr = {}
        for per, x, y in (("2016 to 21 Oct 2024 (out of sample)", "2016-01-01", str(LIVE_FROM)), ("live weeks", str(LIVE_FROM), "2100-01-01"), ("2016 on", "2016-01-01", "2100-01-01")):
            dd = d[(d.t_in >= x) & (d.t_in < y)]; b = LA.block(dd); b["max_dd_pct"] = LA.dd_pct(dd) if len(dd) else None; rr[per] = b
            print("ACCOUNT", nm, per, {q: b.get(q) for q in ("trades", "win", "usd", "pf", "pf_stress", "usd_stress", "max_dd", "max_dd_pct")}, flush=True)
        rr["skipped"] = {q: int(v) for q, v in a.skip.value_counts().items() if q}
        res[f"account {nm}"] = rr
    (out / "gr-rebuild2-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    full.round(4).to_csv(out / "gr-rebuild2-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
