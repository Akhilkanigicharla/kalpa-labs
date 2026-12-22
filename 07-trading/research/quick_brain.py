"""A521 (22 Dec 2026): a machine-learning brain made only for quick gold trades, tested against v1.9.

Sir's ask: an ML brain good enough to take quick trades (+$2 to +$3) and win. A520 showed that taking the old strategies'
entries and closing them at +$2/+$3 loses after costs, because their stops are far away. This brain is built the other way
round, following the published methods we found (triple-barrier labels, predict the result in R and trade only when the
predicted edge beats the cost; trend/volatility state as inputs):

* Every closed M5 bar is a possible quick trade, long and short, entered at the next minute's open (spread $0.20 paid,
  stop checked before target inside a minute), with a small stop and target and a 60-minute time exit.
* Five trade shapes: +$2/-$2, +$3/-$3, +$2/-$4, +1 ATR/-1 ATR and +1.5 ATR/-1 ATR (M5 ATR, stop at least $1.50).
* LightGBM learns the trade's result in R from ~40 inputs known at the bar close (moves over 5 min to 1 day, M5/H1/D1
  ATR, range position, EMAs, RSI on M5/M15/H1/H4, day high/low/open distances, round-number distance, hour, weekday).
* Walk-forward, quarterly from 2017: train on the 3 years before the quarter (5-day gap), pick the cut-off on the
  6 months after that and before the quarter, then trade the quarter. No future data is used. One quick trade open
  at a time. The shape is also picked per quarter by the same 6-month check ("auto").
* Placebo: the same brain trained on shuffled results. Then every list goes through the same fixed $10K account as
  v1.9 (0.30% risk a trade, $150 day stop, 2% open-risk cap) and is costed at normal and double spread.

Pass rule (fixed before any result, written in best-bots-ideas section 13): the quick brain goes forward only if
(a) "auto" alone or v1.9 + auto makes more after double costs than v1.9 over 2017 to Dec 2026, (b) auto alone is above
zero after double costs in 2017-2020, 2021-2024, 2025 on and the last 12 months, and (c) auto beats its placebo by at
least 0.03R a trade after double costs. Otherwise v1.9 stays and the result is reported as is.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from numba import njit
except ImportError:  # local syntax checks only; the runner has numba
    def njit(*a, **kw):
        return (lambda f: f) if not (len(a) == 1 and callable(a[0])) else a[0]

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import best_bots_ideas as BB  # noqa: E402
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

MAIN = BS.MAIN
HOLD = 60
SHAPES = {"+$2 / -$2": ("usd", 2.0, 2.0), "+$3 / -$3": ("usd", 3.0, 3.0), "+$2 / -$4": ("usd", 2.0, 4.0),
          "+1 ATR / -1 ATR": ("atr", 1.0, 1.0), "+1.5 ATR / -1 ATR": ("atr", 1.5, 1.0)}
FIRST_Q, LAST_Q = "2017-01-01", "2027-01-01"
TRAIN_Y, VAL_M, EMBARGO = 3, 6, pd.Timedelta(days=5)
QUANTS = (0.995, 0.99, 0.98, 0.95, 0.9, 0.8)
MARGIN = 0.03
import os  # noqa: E402
if os.environ.get("QUICK_SMOKE"):          # fast end-to-end check before the full run
    FIRST_Q, LAST_Q = "2020-01-01", "2020-07-01"; SHAPES = dict(list(SHAPES.items())[:2])


def rsi(c: pd.Series, n=14):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def atr(b: pd.DataFrame, n=14):
    pc = b.close.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def ohlc(m, rule):
    return m.resample(rule, label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def higher(m5_idx, b: pd.DataFrame, cols, rule):
    """Values of the last COMPLETED higher bar at each M5 decision time (decision = M5 bar end)."""
    s = b[cols].copy(); s.index = s.index + pd.Timedelta(rule)                      # known at bar end
    return s.reindex(m5_idx + pd.Timedelta("5min"), method="ffill").set_axis(m5_idx)


def features(m: pd.DataFrame):
    b = ohlc(m, "5min"); c = b.close; a5 = atr(b); f = pd.DataFrame(index=b.index)
    f["atr5"] = a5; f["atr5_rel"] = a5 / a5.rolling(288 * 5).median()
    for k in (1, 2, 3, 6, 12, 24, 48, 96, 288):
        f[f"d_mom{k}"] = (c - c.shift(k)) / a5
    for n in (12, 48, 288):
        hi, lo = b.high.rolling(n).max(), b.low.rolling(n).min(); f[f"d_pos{n}"] = (c - lo) / (hi - lo).replace(0, np.nan) - 0.5
        f[f"rng{n}"] = (hi - lo) / a5
    for n in (20, 50, 200):
        e = c.ewm(span=n, adjust=False).mean(); f[f"d_ema{n}"] = (c - e) / a5
    f["d_ema20_slope"] = (c.ewm(span=20, adjust=False).mean().diff(3)) / a5
    f["d_rsi5"] = rsi(c) - 50
    f["d_body"] = (b.close - b.open) / (b.high - b.low).replace(0, np.nan)
    f["d_wick"] = ((b.high - b[["open", "close"]].max(axis=1)) - (b[["open", "close"]].min(axis=1) - b.low)) / a5
    f["d_last3"] = np.sign(c.diff()).rolling(3).sum()
    r1 = np.log(m.close).diff(); f["rv60"] = r1.rolling(60).std().resample("5min", label="left", closed="left").last().reindex(b.index) * c / a5
    for rule, tag in (("15min", "m15"), ("1h", "h1"), ("4h", "h4")):
        hb = ohlc(m, rule); hb["rsi"] = rsi(hb.close) - 50; hb["atr"] = atr(hb)
        hb["slope"] = hb.close.ewm(span=20, adjust=False).mean().diff(3) / hb["atr"]; hb["dist"] = (hb.close - hb.close.ewm(span=20, adjust=False).mean()) / hb["atr"]
        h = higher(b.index, hb, ["rsi", "slope", "dist", "atr"], rule)
        f[f"d_rsi_{tag}"] = h.rsi.values; f[f"d_slope_{tag}"] = h.slope.values; f[f"d_dist_{tag}"] = h.dist.values; f[f"atr_{tag}_rel"] = (h.atr / a5).values
    day = b.index.normalize(); g = b.groupby(day)
    dh, dl, do = g.high.cummax(), g.low.cummin(), g.open.transform("first")
    dd = ohlc(m, "1D"); dd = dd[dd.index.dayofweek < 5]; dd["atr"] = atr(dd)
    prev = dd[["high", "low", "close", "atr"]].shift().reindex(day).set_axis(b.index)
    f["d_day_open"] = (c - do) / a5; f["d_day_pos"] = (c - dl) / (dh - dl).replace(0, np.nan) - 0.5; f["day_rng_atr"] = (dh - dl) / prev.atr
    f["d_prev_high"] = (c - prev.high) / a5; f["d_prev_low"] = (c - prev.low) / a5; f["d_prev_close"] = (c - prev.close) / a5
    f["atr_d1_rel"] = prev.atr / a5
    f["r10"] = ((c % 10) - 5) / a5; f["r50"] = ((c % 50) - 25) / a5
    f["hour"] = b.index.hour; f["wday"] = b.index.dayofweek
    return b, f


@njit(cache=True)
def run_all(o, h, l, c, mins, ii, ss, en, st, tp, xx, sp):
    n = len(ii); ex = np.empty(n); jj = np.empty(n, np.int64)
    for k in range(n):
        e, j = BB._sim(o, h, l, c, mins, ii[k], ss[k], en[k], st[k], tp[k], xx[k], np.nan, np.nan, np.nan, sp, 0.1, -1)
        ex[k] = e; jj[k] = j
    return ex, jj


def candidates(k, b, f):
    """Entry minute for each M5 bar (its end), only if the gate is open for the whole hour and the minutes are contiguous."""
    ends = b.index + pd.Timedelta("5min"); ii = k.idx.get_indexer(ends)
    ok = ii >= 0; ii = np.where(ok, ii, 0); xx = np.minimum(ii + HOLD, k.n - 1)
    span = (k.idx[xx] - k.idx[ii]).total_seconds().values / 60.0
    cl = np.concatenate([[0], np.cumsum(k.closed.astype(np.int64))]); closed_any = (cl[xx + 1] - cl[ii]) > 0
    ok &= (span <= HOLD + 10) & ~closed_any & f.notna().all(axis=1).values & (b.index >= pd.Timestamp("2013-06-01"))
    return np.flatnonzero(ok), ii, xx


def label(k, f, rows, ii, xx, shape):
    kind, a, z = SHAPES[shape]; out = {}
    for s in (1, -1):
        i = ii[rows]; en = k.o[i] + (BB.SP if s > 0 else 0.0)
        if kind == "usd":
            tpd, sld = np.full(len(i), a), np.full(len(i), z)
        else:
            a5 = f.atr5.values[rows]; sld = np.maximum(z * a5, N.MIN_RISK); tpd = a * sld / z
        st = en - s * sld; tp = en + s * tpd
        ex, jj = run_all(k.o, k.h, k.l, k.c, k.mins, i.astype(np.int64), np.full(len(i), s, np.int64), en, st, tp, xx[rows].astype(np.int64), float(BB.SP))
        out[s] = pd.DataFrame(dict(row=rows, side=s, entry=en, stop=st, t_in=k.idx[i], t_out=k.idx[jj], r=(ex - en) * s / sld, risk=sld))
    return pd.concat([out[1], out[-1]], ignore_index=True)


def design(f, lab):
    X = f.iloc[lab.row.values].reset_index(drop=True).copy(); s = lab.side.values
    for col in X.columns:
        if col.startswith("d_"):
            X[col] = X[col].values * s
    X["side"] = s; X["risk"] = lab.risk.values; X["risk_atr"] = lab.risk.values / X.atr5.values
    return X.astype(np.float32)


def fit(X, y, seed=0, trees=300):
    import lightgbm as lgb
    mdl = lgb.LGBMRegressor(n_estimators=trees, learning_rate=0.05, num_leaves=31, min_child_samples=400, subsample=0.7, subsample_freq=1,
                            colsample_bytree=0.8, reg_lambda=5.0, random_state=seed, verbose=-1, n_jobs=-1)
    return mdl.fit(X, y)


def one_open(t):
    """Keep at most one quick trade open: walk in time, take the best prediction at each bar if nothing is open."""
    t = t.sort_values(["t_in", "pred"], ascending=[True, False]); keep = []; busy = pd.Timestamp.min
    for j, (ti, to) in enumerate(zip(t.t_in.values, t.t_out.values)):
        if ti >= busy:
            keep.append(j); busy = to
    return t.iloc[keep]


def walk(f, lab, X, shuffle=False):
    """Quarter by quarter. Returns picked OOS trades (with pred) and the per-quarter validation score."""
    ystress = lab.r.values - BB.STRESS / lab.risk.values
    rng = np.random.default_rng(7); picked = []; vscore = {}
    for q0 in pd.date_range(FIRST_Q, LAST_Q, freq="QS")[:-1]:
        q1 = q0 + pd.offsets.QuarterBegin(1); v1 = q0 - EMBARGO; v0 = v1 - pd.DateOffset(months=VAL_M); tr1 = v0 - EMBARGO; tr0 = tr1 - pd.DateOffset(years=TRAIN_Y)
        ti = lab.t_in
        tr = ((ti >= tr0) & (lab.t_out < tr1)).values; va = ((ti >= v0) & (lab.t_out < v1)).values; te = ((ti >= q0) & (ti < q1)).values
        if tr.sum() < 5000 or te.sum() == 0:
            continue
        y = lab.r.values[tr].copy()
        if shuffle:
            rng.shuffle(y)
        mdl = fit(X[tr], y, trees=120 if shuffle else 250)
        pv = mdl.predict(X[va]); best = (0.0, None)
        for qq in QUANTS:
            cut = np.quantile(pv, qq); sel = pv >= cut
            if sel.sum() < 30:
                continue
            vv = lab[va][sel].assign(pred=pv[sel]); vv = one_open(vv); sc = float((vv.r - BB.STRESS / vv.risk).sum())
            if sc > best[0]:
                best = (sc, cut)
        vscore[str(q0.date())] = round(best[0], 2)
        if best[1] is None:
            continue
        pt = mdl.predict(X[te]); sel = pt >= best[1]
        if sel.any():
            picked.append(lab[te][sel].assign(pred=pt[sel], q=str(q0.date()), vsc=best[0]))
    if not picked:
        return pd.DataFrame(columns=list(lab.columns) + ["pred", "q", "vsc"]), vscore
    return pd.concat(picked, ignore_index=True), vscore


def as_list(t, name):
    t = one_open(t) if len(t) else t
    return pd.DataFrame(dict(t_in=t.t_in.values, t_out=t.t_out.values, side=t.side.values, entry=t.entry.values, stop=t.stop.values,
                             r=t.r.values, name=name, w=1.0, setup=-3))


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    base = QF.mtf_features(m, MB.extra_features(BF.features(m, v18), ngs, nge))
    oos_b = base.t_in.values >= np.datetime64(MB.FIRST_TEST)
    v19 = base[np.where(oos_b, QF.q1_wild(base), True) & (base.t_in.values >= np.datetime64("2016-01-01"))][MB.COLS]
    k = BB.Mkt(m, closed); b, f = features(m); rows, ii, xx = candidates(k, b, f)
    print("CANDIDATES", len(rows), "M5 bars", len(b), flush=True)
    res = {"periods": BS.PERIODS, "shapes": {s: list(v) for s, v in SHAPES.items()}, "hold_min": HOLD, "raw": {}, "variants": {}, "val_scores": {}}
    picks = {}; plac = {}
    for shape in SHAPES:
        lab = label(k, f, rows, ii, xx, shape); X = design(f, lab)
        oo = lab[lab.t_in >= FIRST_Q]; rs = oo.r - BB.STRESS / oo.risk
        res["raw"][shape] = dict(trades=int(len(oo)), win=round(float((oo.r > 0).mean()), 4), hit_target=round(float((oo.r > 0.95 * SHAPES[shape][1] / SHAPES[shape][2]).mean()), 4),
                                 avg_r=round(float(oo.r.mean()), 4), avg_r_stress=round(float(rs.mean()), 4), avg_usd_001_stress=round(float((rs * oo.risk).mean()), 3))
        print("RAW", shape, res["raw"][shape], flush=True)
        p, vs = walk(f, lab, X); picks[shape] = p; res["val_scores"][shape] = vs
        pp, _ = walk(f, lab, X, shuffle=True); plac[shape] = pp
        for nm, t in ((shape, p), (shape + " placebo", pp)):
            if len(t):
                tt = one_open(t); s_ = tt.r - BB.STRESS / tt.risk
                res["raw"][nm + " picked"] = dict(trades=int(len(tt)), win=round(float((tt.r > 0).mean()), 4), avg_r=round(float(tt.r.mean()), 4),
                                                   avg_r_stress=round(float(s_.mean()), 4), avg_usd_001_stress=round(float((s_ * tt.risk).mean()), 3))
                print("PICKED", nm, res["raw"][nm + " picked"], flush=True)
        del lab, X
    def auto(src):
        qs = sorted({q for p in src.values() for q in p.q.unique()}) if any(len(p) for p in src.values()) else []
        parts = []
        for q in qs:
            sc = {s: (p[p.q == q].vsc.iloc[0] if (p.q == q).any() else -1e9) for s, p in src.items()}
            s = max(sc, key=sc.get)
            if sc[s] > 0:
                parts.append(src[s][src[s].q == q])
        return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=picks[next(iter(picks))].columns)
    au, ap = auto(picks), auto(plac)
    for nm, t in (("Quick brain auto", au), ("Quick brain auto placebo", ap)):
        if len(t):
            tt = one_open(t); s_ = tt.r - BB.STRESS / tt.risk
            res["raw"][nm + " picked"] = dict(trades=int(len(tt)), win=round(float((tt.r > 0).mean()), 4), avg_r_stress=round(float(s_.mean()), 4))
            print("PICKED", nm, res["raw"][nm + " picked"], flush=True)
    lists = {"v1.9 (now on the demo)": v19, "Quick brain auto": as_list(au, "Quick"), "v1.9 + quick brain auto": pd.concat([v19] + ([as_list(au, "Quick")] if len(au) else []), ignore_index=True),
             "Quick brain auto placebo": as_list(ap, "Quick placebo")}
    for shape, p in picks.items():
        lists[f"Quick brain {shape}"] = as_list(p, "Quick " + shape)
    frames = []
    for nm, sel in lists.items():
        if not len(sel):
            print("EMPTY", nm, flush=True); continue
        sel = sel.assign(t_in=pd.to_datetime(sel.t_in), t_out=pd.to_datetime(sel.t_out), side=sel.side.astype(int), w=sel.w.astype(float),
                         entry=sel.entry.astype(float), stop=sel.stop.astype(float), r=sel.r.astype(float))
        r, d = BS.account(nm, sel)
        for p_, (x, y) in BS.PERIODS.items():
            r[p_].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        print("DAILY", nm, {p_: {q: r[p_].get(q) for q in ("green_share", "worst_day")} for p_ in BS.PERIODS}, flush=True)
        res["variants"][nm] = r; frames.append(d)
    v = res["variants"]; b0 = v["v1.9 (now on the demo)"][MAIN]
    qa = v.get("Quick brain auto", {}); qp = res["raw"].get("Quick brain auto placebo picked", {}); qr = res["raw"].get("Quick brain auto picked", {})
    a_ok = bool(qa) and qa[MAIN]["usd_stress"] > b0["usd_stress"]
    c_ok = "v1.9 + quick brain auto" in v and v["v1.9 + quick brain auto"][MAIN]["usd_stress"] > b0["usd_stress"]
    b_ok = bool(qa) and all((qa[p_].get("usd_stress") or 0) > 0 for p_ in ("2017-2020", "2021-2024", "2025 to Dec 2026", "last 12 months"))
    pl_ok = bool(qr) and qr.get("avg_r_stress", -9) - qp.get("avg_r_stress", 0) >= MARGIN
    res["verdict"] = dict(a_more_than_v19=bool(a_ok or c_ok), a_alone=bool(a_ok), a_combined=bool(c_ok), b_every_period_positive=b_ok, c_beats_placebo=bool(pl_ok),
                          passes=bool((a_ok or c_ok) and b_ok and pl_ok))
    print("VERDICT", res["verdict"], flush=True)
    (out / "quick-brain-2026-12-22.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "quick-brain-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
