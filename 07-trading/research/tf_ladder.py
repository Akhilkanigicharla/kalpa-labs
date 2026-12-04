"""A369: the bot's own fresh_v engine on every timeframe (15m to 1d) and exit tests on the live fresh_v strategies.

Pass rules: research/validation/timeframe-ladder-test-2026-12-04.md section 0 (committed before results).
The numba functions below are a speed port of src/msnr.py (levels, track, fresh_v), msnr_gold_robust.filt and
src/smc.py (simulate, placebo); `--verify` checks the port against best_combo_gold.msnr_trades trade for trade.
Usage (from 07-trading): python3 research/tf_ladder.py /path/xauusd_M1.parquet /tmp/wa21_1x.pkl [--verify]
Research only, not investment advice."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import gold_ema9_msnr as g  # noqa: E402
import scalp14 as S  # noqa: E402
from winner_anatomy import utc_to_srv, dsr  # noqa: E402

COST = 0.40
SPLIT = pd.Timestamp("2018-01-01")
N_TRIALS = 111
PARAMS = {"15min": (20, 48), "30min": (20, 48), "1h": (20, 48), "2h": (10, 24), "4h": (10, 20),
          "6h": (10, 20), "8h": (10, 20), "12h": (10, 20), "1D": (10, 20)}
LIVE = {("1h", "long"): 1.0, ("2h", "long"): 1.0, ("2h", "short"): 1.0, ("4h", "long"): 0.5}
NEW_TF = ("15min", "30min", "6h", "8h", "12h", "1D")


# ----------------------------------------------------------------- numba port of the repo engine
@njit(cache=True)
def _levels(o, c, k):
    n = len(o)
    known = np.empty(n, np.int64); price = np.empty(n, np.float64); kind = np.empty(n, np.int8); m = 0
    for i in range(1, n):
        a = np.sign(c[i - 1] - o[i - 1]); b = np.sign(c[i] - o[i])
        if a == 1 and b == -1:
            kd = -1
        elif a == -1 and b == 1:
            kd = 1
        else:
            continue
        p = i - 1; kn = i
        if k > 0:
            lo = p - k; hi = p + k + 1
            if lo < 0 or hi > n:
                continue
            mx = c[lo]; mn = c[lo]
            for q in range(lo, hi):
                if c[q] > mx:
                    mx = c[q]
                if c[q] < mn:
                    mn = c[q]
            if (kd == -1 and c[p] < mx) or (kd == 1 and c[p] > mn):
                continue
            kn = max(i, p + k)
        known[m] = kn; price[m] = c[p]; kind[m] = kd; m += 1
    return known[:m], price[:m], kind[:m]


@njit(cache=True)
def _zones(c, ok, known, price, kind, fill, zk, zl):
    """fresh_v zones (bar, level index) in the repo's order (by level, then time). fill=False only counts."""
    n = len(c); m = 0
    for j in range(len(known)):
        p = price[j]; sup = kind[j] == 1; t0 = known[j]
        if sup and ok[t0] and c[t0] > p:
            if fill:
                zk[m] = t0; zl[m] = j
            m += 1
        for t in range(t0 + 1, n):
            if sup:
                if c[t] < p:
                    sup = False
            elif c[t] > p:
                sup = True
                if ok[t]:
                    if fill:
                        zk[m] = t; zl[m] = j
                    m += 1
    return m


@njit(cache=True)
def _simulate(h, lo, c, o, zk, ztop, zstop, wait, hold, rr, partial):
    """Port of smc.simulate (one trade at a time). partial=1: half off at rr, stop to entry, rest to 2*rr.
    Returns entry_bar, exit_bar, entry, stop, exit1, exit2 (exit1 == exit2 unless the half was taken)."""
    n = len(h); nz = len(zk)
    eb = np.empty(nz, np.int64); xb = np.empty(nz, np.int64)
    en = np.empty(nz); st = np.empty(nz); x1 = np.empty(nz); x2 = np.empty(nz)
    m = 0; busy = -1
    for z in range(nz):
        ka = zk[z]
        if ka <= busy:
            continue
        top = ztop[z]; stop = zstop[z]
        if top - stop <= 0 or top <= 0:
            continue
        e = -1; px = 0.0
        for i in range(ka + 1, min(ka + 1 + wait, n)):
            if lo[i] <= top:
                e = i; px = min(top, o[i])
                break
        if e < 0 or px <= stop:
            continue
        risk = px - stop
        target = px + rr * risk
        half = False; first = 0.0; cur_stop = stop; done = False; ex = 0; exit_px = 0.0
        end = min(e + hold, n)
        for i in range(e, end):
            if lo[i] <= cur_stop:
                exit_px = min(cur_stop, o[i]) if i > e else cur_stop
                ex = i; done = True
                break
            if (h[i] >= target and i > e) or (i == e and c[i] >= target):
                tp = max(target, o[i]) if i > e else target
                if partial == 1 and not half:
                    half = True; first = tp; cur_stop = px; target = px + 2 * rr * risk
                    continue
                exit_px = tp; ex = i; done = True
                break
        if not done:
            ex = end - 1; exit_px = c[ex]
        eb[m] = e; xb[m] = ex; en[m] = px; st[m] = stop
        x1[m] = first if half else exit_px; x2[m] = exit_px
        m += 1; busy = ex
    return eb[:m], xb[:m], en[:m], st[:m], x1[:m], x2[:m]


@njit(cache=True)
def _simulate_chrono(h, lo, c, o, zk, ztop, zstop, wait, hold, rr):
    """Same entry/exit rules as _simulate, but in clock order: when flat, the pending zone that price touches FIRST
    gets the trade (highest fill price in the bar; ties go to the earliest zone). _simulate instead lets the
    earliest-KNOWN zone win even when another zone was touched before it, which drops trades after the fact."""
    n = len(h); nz = len(zk)
    eb = np.empty(nz, np.int64); xb = np.empty(nz, np.int64)
    en = np.empty(nz); st = np.empty(nz); x1 = np.empty(nz); x2 = np.empty(nz)
    m = 0; last_exit = -1; z0 = 0; i = 1
    while i < n:
        lowk = max(i - wait, last_exit + 1)               # zones known in [lowk, i-1] are pending
        while z0 < nz and zk[z0] < lowk:
            z0 += 1
        best = -1; best_px = -1.0
        z = z0
        while z < nz and zk[z] < i:
            top = ztop[z]; stop = zstop[z]
            if top - stop > 0 and top > 0 and lo[i] <= top:
                px = min(top, o[i])
                if px > stop and px > best_px:
                    best = z; best_px = px
            z += 1
        if best < 0:
            i += 1
            continue
        e = i; px = best_px; stop = zstop[best]
        target = px + rr * (px - stop)
        done = False; ex = 0; exit_px = 0.0; end = min(e + hold, n)
        for j in range(e, end):
            if lo[j] <= stop:
                exit_px = min(stop, o[j]) if j > e else stop
                ex = j; done = True
                break
            if (h[j] >= target and j > e) or (j == e and c[j] >= target):
                exit_px = max(target, o[j]) if j > e else target
                ex = j; done = True
                break
        if not done:
            ex = end - 1; exit_px = c[ex]
        eb[m] = e; xb[m] = ex; en[m] = px; st[m] = stop; x1[m] = exit_px; x2[m] = exit_px
        m += 1; last_exit = ex; i = ex + 1
    return eb[:m], xb[:m], en[:m], st[:m], x1[:m], x2[:m]


def zones_for(d: pd.DataFrame):
    """Filtered fresh_v zones on (oriented) bars: known_at, top, stop, sorted by known_at (stable)."""
    o, c = d.open.values, d.close.values
    pc = d.close.shift()
    a = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean().values
    e = g.ema(d.close).values
    ok = np.isfinite(a) & (c > e) & (e > np.r_[e[-1], e[:-1]])
    known, price, kind = _levels(o, c, 2)
    m = _zones(c, ok, known, price, kind, False, np.empty(0, np.int64), np.empty(0, np.int64))
    zk = np.empty(m, np.int64); zl = np.empty(m, np.int64)
    _zones(c, ok, known, price, kind, True, zk, zl)
    top = price[zl]; stop = top - a[zk]
    order = np.argsort(zk, kind="stable")
    return zk[order], top[order], stop[order]


def trades(x: pd.DataFrame, tf: str, side: str, rr=2.0, partial=0, placebo_seed=None, chrono=False):
    real = g.clean(x)
    d = real if side == "long" else pd.DataFrame({"open": 1 / real.open, "high": 1 / real.low, "low": 1 / real.high,
                                                  "close": 1 / real.close}, index=real.index)
    zk, top, stop = zones_for(d)
    c = d.close.values
    if placebo_seed is not None:
        rng = np.random.default_rng(placebo_seed)
        mask = np.ones(len(d), bool); mask[zk] = False; mask[:30] = False; mask[-30:] = False
        j = rng.choice(np.nonzero(mask)[0], size=len(zk))
        base = c[zk]
        top, stop, zk = c[j] * (1 + (top - base) / base), c[j] * (1 + (stop - base) / base), j
        order = np.argsort(zk, kind="stable"); zk, top, stop = zk[order], top[order], stop[order]
    wait, hold = PARAMS[tf]
    if chrono:
        eb, xb, en, st, x1, x2 = _simulate_chrono(d.high.values, d.low.values, c, d.open.values, zk, top, stop, wait, hold, rr)
    else:
        eb, xb, en, st, x1, x2 = _simulate(d.high.values, d.low.values, c, d.open.values, zk, top, stop, wait, hold, rr, partial)
    if side == "long":
        gross = 0.5 * (x1 - en) + 0.5 * (x2 - en); risk = en - st
    else:
        gross = 0.5 * (1 / en - 1 / x1) + 0.5 * (1 / en - 1 / x2); risk = 1 / st - 1 / en
    return pd.DataFrame(dict(t_in=d.index[eb], t_out=d.index[xb], side=1 if side == "long" else -1, entry_bar=eb, exit_bar=xb,
                             entry=en, exit=x2, risk=risk, r=(gross - COST) / risk, r2=(gross - 2 * COST) / risk))


# ----------------------------------------------------------------- stats
def sharpe(d):
    return float(d.mean() / d.std() * np.sqrt(252)) if d.std() > 0 else 0.0


def daily(t, wcol=None):
    v = t.r * (t[wcol] if wcol else 1.0)
    return v.groupby(pd.DatetimeIndex(t.t_out).normalize()).sum()


def dd(v):
    eq = np.cumsum(v)
    return float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(v) else 0.0


def sleeve_stats(t, min_trades):
    a, b = t[t.t_in < SPLIT], t[t.t_in >= SPLIT]
    months = max(1.0, (t.t_out.max() - t.t_in.min()).days / 30.4)
    yr = t.groupby(t.t_out.dt.year).r.sum()
    return dict(trades=len(t), per_month=round(len(t) / months, 1), win_pct=round(float((t.r > 0.05).mean() * 100), 1),
                avg_r=round(float(t.r.mean()), 4), avg_r_2009_2017=round(float(a.r.mean()), 4),
                avg_r_2018_2026=round(float(b.r.mean()), 4), avg_r_2x_cost=round(float(t.r2.mean()), 4),
                avg_stop_usd=round(float(t.risk.mean()), 2), total_r=round(float(t.r.sum()), 1),
                worst_drop_r=round(dd(t.sort_values("t_out").r.values), 1),
                years_positive=f"{int((yr > 0).sum())}/{len(yr)}", min_trades=min_trades)


def port_stats(t, wcol="w"):
    t = t.sort_values("t_out")
    v = (t.r * t[wcol]).values
    d = daily(t, wcol); d = d.reindex(pd.bdate_range(d.index.min(), d.index.max()), fill_value=0.0)
    ha = t.t_out < SPLIT
    tot = float(v.sum()); w = dd(v)
    return dict(trades=len(t), total_r=round(tot, 1), total_r_2009_2017=round(float(v[ha.values].sum()), 1),
                total_r_2018_2026=round(float(v[~ha.values].sum()), 1), worst_drop_r=round(w, 1),
                r_per_drop=round(tot / abs(w), 1) if w else None, sharpe=round(sharpe(d), 2),
                sharpe_2009_2017=round(sharpe(d[d.index < SPLIT]), 2), sharpe_2018_2026=round(sharpe(d[d.index >= SPLIT]), 2))


# ----------------------------------------------------------------- main
def verify(frames):
    import best_combo_gold as b
    x = frames["1h"]["2019-01-01":"2020-12-31"]
    b.MSNR_COST = 0.0
    for side in ("long", "short"):
        ref = b.msnr_trades(x, "1h", "fresh_v", side)
        mine = trades(x, "1h", side)
        same = len(ref) == len(mine) and (ref.t_in.values == mine.t_in.values).all() and (ref.t_out.values == mine.t_out.values).all()
        print(f"verify 1h {side}: repo {len(ref)} trades, port {len(mine)} trades, identical times: {bool(same)}", flush=True)
        if not same:
            return 1
    return 0


def main(path, pkl, *flags):
    m1 = S.load_m1(path)
    m1.index = utc_to_srv(m1.index)
    m1 = m1[~m1.index.duplicated()].sort_index()
    frames = {tf: m1.resample(tf).agg(S.AGG).dropna() for tf in PARAMS}
    if "--verify" in flags:
        return verify(frames)
    res = {"reference_live": {}, "T": {}, "E": {}}
    live_trades = {}
    for (tf, side), w in LIVE.items():
        t = trades(frames[tf], tf, side)
        live_trades[(tf, side)] = t.assign(w=w)
        res["reference_live"][f"{tf} {side}"] = sleeve_stats(t, 300)
        print("ref", tf, side, res["reference_live"][f"{tf} {side}"], flush=True)
    passed = {}
    for tf in NEW_TF:
        for side in ("long", "short"):
            t = trades(frames[tf], tf, side)
            mn = 150 if tf in ("12h", "1D") else 300
            s = sleeve_stats(t, mn)
            pl = [float(trades(frames[tf], tf, side, placebo_seed=k).r.mean()) for k in range(10)]
            s["placebo_avg_r_mean"], s["placebo_avg_r_max"] = round(float(np.mean(pl)), 4), round(float(np.max(pl)), 4)
            s["pass"] = bool(s["trades"] >= mn and s["avg_r_2009_2017"] >= 0.05 and s["avg_r_2018_2026"] >= 0.05
                             and s["avg_r_2x_cost"] > 0 and s["avg_r"] > s["placebo_avg_r_max"])
            res["T"][f"{tf} {side}"] = s
            if s["pass"]:
                passed[f"{tf} {side}"] = t
            print("T", tf, side, s, flush=True)
    # C: combine with the bot
    b = pickle.loads(Path(pkl).read_bytes()); b = b[0] if isinstance(b, tuple) else b
    lo, hi = m1.index[0] + pd.Timedelta("20D"), b.t_out.max()
    b = b[(b.t_in >= lo) & (b.t_out <= hi)][["t_in", "t_out", "r", "w"]]
    res["C"] = {"bot": port_stats(b), "passed": list(passed)}
    if passed:
        add = pd.concat([t[(t.t_in >= lo) & (t.t_out <= hi)].assign(w=0.5)[["t_in", "t_out", "r", "w"]] for t in passed.values()])
        up = port_stats(pd.concat([b, add])); base = res["C"]["bot"]
        da = daily(add, "w"); da = da.reindex(pd.bdate_range(lo.normalize(), hi.normalize()), fill_value=0.0)
        up["added_sleeves"] = port_stats(add)
        up["deflated_sharpe_prob"] = dsr(da.values, N_TRIALS, float(np.var([sharpe(daily(t)) / np.sqrt(252) for t in passed.values()]) or 1e-4))["dsr"]
        up["pass"] = bool(up["total_r_2009_2017"] > base["total_r_2009_2017"] and up["total_r_2018_2026"] > base["total_r_2018_2026"]
                          and up["r_per_drop"] > base["r_per_drop"] and up["sharpe_2009_2017"] >= base["sharpe_2009_2017"]
                          and up["sharpe_2018_2026"] >= base["sharpe_2018_2026"] and up["deflated_sharpe_prob"] >= 0.95)
        res["C"]["bot_plus_passed"] = up
    print("C", res["C"], flush=True)
    # E: exits on the live fresh_v strategies
    def book(rr, partial):
        return pd.concat([trades(frames[tf], tf, side, rr=rr, partial=partial).assign(w=w) for (tf, side), w in LIVE.items()])
    base_t = pd.concat(live_trades.values())
    base = port_stats(base_t); base["total_r_2x_cost"] = round(float((base_t.r2 * base_t.w).sum()), 1)
    res["E"]["baseline 2R"] = base
    for name, (rr, partial) in {"E1 target 1.5R": (1.5, 0), "E2 target 3R": (3.0, 0), "E3 half at 2R, rest to 4R": (2.0, 1)}.items():
        t = book(rr, partial); s = port_stats(t); s["total_r_2x_cost"] = round(float((t.r2 * t.w).sum()), 1)
        s["win_pct"] = round(float((t.r > 0.05).mean() * 100), 1)
        s["pass"] = bool(s["total_r_2009_2017"] > base["total_r_2009_2017"] and s["total_r_2018_2026"] > base["total_r_2018_2026"]
                         and s["total_r_2x_cost"] > base["total_r_2x_cost"] and s["worst_drop_r"] >= 1.10 * base["worst_drop_r"])
        res["E"][name] = s
        print("E", name, s, flush=True)
    print("E baseline", base, flush=True)
    (HERE.parent / "reports" / "timeframe-ladder-2026-12-04.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
