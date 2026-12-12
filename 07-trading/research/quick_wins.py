"""A490: quick wins study (11 Dec 2026). Same entries as the v1.4 strategies, different trade management:
moving (trailing) stop, quicker take-profit, a capped 3-leg grid, and a walk-forward ML confidence filter.

Asked by Akhil on 12 Dec 02:19 IST after the two quick EMT wins of 11 Dec. Demo-only research: nothing here places,
changes or cancels an order. Prices: OANDA XAU_USD 1-minute (public Hugging Face set bunqi/OANDA_XAUUSD_Gold), so
levels differ a little from MetaQuotes-Demo.
Usage (from 07-trading): python3 research/quick_wins.py /tmp/oanda_m1.parquet [out_dir]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402

SPREAD = N.SPREAD                    # 0.20 USD per oz, the cost used in every replay
RISK_USD = 30.0                      # E8 $10K at 0.30% risk, weight 1.0
TODAY = "2026-12-11"
TRAIN_END = "2020-01-01"             # ML confidence: first model trained only on trades before this, then yearly refits

# name: (lock_at R, lock_to R, trail R, take-profit cap R, partial at R, partial share, grid steps R)
VARIANTS = {
    "v14_now":       (None, None, None, None, None, 0.0, ()),
    "trail_0.5":     (0.5, 0.1, 0.5, None, None, 0.0, ()),
    "trail_0.3":     (0.3, 0.05, 0.35, None, None, 0.0, ()),
    "quick_tp_1R":   (0.5, 0.0, None, 1.0, None, 0.0, ()),
    "half_at_0.5R":  (0.5, 0.0, 0.6, None, 0.5, 0.5, ()),
    "grid3_trail":   (0.5, 0.1, 0.5, None, None, 0.0, (0.3, 0.6)),
}


def strategies(m: pd.DataFrame) -> dict:
    import exhaustion_mean as EM
    import ob_strength as OB
    import valid_fvg as FV
    import vwap_breakout_fail as VB
    out = {"EMT M5": EM.signals(m), "Order block H1": OB.signals(m)["strong"]}
    for name, fn in (("Valid FVG H1", FV.signals), ("VWAP fail M5", VB.signals)):
        try:
            out[name] = fn(m)
        except Exception as x:                                   # keep the study going if one generator breaks
            print(name, "skipped:", x, flush=True)
    return out


def manage(o, h, l, a, x, side, entry, stop, tgt, v):
    """One trade (or one grid basket) from bar a to the time exit at bar x. Prices are bid: a buy exits at bid, a sell
    exits at bid + spread. Inside a bar the stop is checked before the target (the cautious order). Returns
    (R of a full-size trade, exit bar, max legs used)."""
    lock_at, lock_to, trail, tp_cap, part_at, part_sh, grid = v
    risk = abs(entry - stop); s = side
    tgt_px = tgt if np.isfinite(tgt) else np.nan
    if tp_cap is not None:
        cap = entry + s * tp_cap * risk
        tgt_px = cap if not np.isfinite(tgt_px) else (min(tgt_px, cap) if s > 0 else max(tgt_px, cap))
    legs = [(entry, 1.0 / (1 + len(grid)))] if grid else [(entry, 1.0)]
    pending = [entry - s * g * risk for g in grid]
    cur = stop; peak = 0.0; banked = 0.0; left = 1.0
    for i in range(a, x):
        adv = l[i] if s > 0 else h[i] + SPREAD           # worst exit price in the bar
        fav = h[i] if s > 0 else l[i] + SPREAD           # best exit price in the bar
        # grid legs fill on the way against us (before the stop check, at their limit price)
        while pending and ((s > 0 and l[i] <= pending[0]) or (s < 0 and h[i] + 0.0 >= pending[0])):
            if (s > 0 and pending[0] <= cur) or (s < 0 and pending[0] >= cur):
                pending = []; break
            legs.append((pending.pop(0), legs[0][1]))
        if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
            px = cur if (s > 0 and o[i] > cur) or (s < 0 and o[i] + SPREAD < cur) else (o[i] if s > 0 else o[i] + SPREAD)
            return banked + left * sum(w * s * (px - e) for e, w in legs) / risk, i, len(legs)
        if np.isfinite(tgt_px) and ((s > 0 and fav >= tgt_px) or (s < 0 and fav <= tgt_px)):
            return banked + left * sum(w * s * (tgt_px - e) for e, w in legs) / risk, i, len(legs)
        peak = max(peak, s * (fav - entry) / risk)
        if part_at is not None and left == 1.0 and peak >= part_at:
            px = entry + s * part_at * risk
            banked += part_sh * sum(w * s * (px - e) for e, w in legs) / risk; left = 1.0 - part_sh
        if lock_at is not None and peak >= lock_at:
            pending = []                                     # no more grid legs once the trade is working
            lk = entry + s * lock_to * risk
            cur = max(cur, lk) if s > 0 else min(cur, lk)
            if trail is not None:
                tr = entry + s * (peak - trail) * risk
                cur = max(cur, tr) if s > 0 else min(cur, tr)
    px = o[x] if s > 0 else o[x] + SPREAD
    return banked + left * sum(w * s * (px - e) for e, w in legs) / risk, x, len(legs)


def features(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """What the ML confidence model sees at the moment of entry (nothing from after the entry bar)."""
    f5 = m.resample("5min").agg(N.AGG).dropna(); pc = f5.close.shift(1)
    tr = pd.concat([f5.high - f5.low, (f5.high - pc).abs(), (f5.low - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean().shift(1)
    ema = f5.close.ewm(span=50, adjust=False).mean().shift(1); mom = (f5.close - f5.close.shift(12)).shift(1)
    rank = atr / atr.rolling(288 * 20, min_periods=500).mean()
    day_rng = (f5.high.groupby(f5.index.normalize()).cummax() - f5.low.groupby(f5.index.normalize()).cummin()).shift(1)
    k = np.searchsorted(f5.index.values, t.t_in.values, "right") - 1; k = np.clip(k, 0, len(f5) - 1)
    s = np.where(t.side == "buy", 1.0, -1.0); a = atr.values[k]; hr = t.t_in.dt.hour + t.t_in.dt.minute / 60
    out = pd.DataFrame(dict(hs=np.sin(2 * np.pi * hr / 24), hc=np.cos(2 * np.pi * hr / 24), stop_atr=(t.entry - t.stop).abs().values / a,
                            trend=s * (f5.close.values[k] - ema.values[k]) / a, mom=s * mom.values[k] / a, atr_rank=rank.values[k],
                            day_rng=day_rng.values[k] / a, buy=s))
    for name in t.strategy.unique():
        out["is_" + name] = (t.strategy == name).astype(float).values
    return out.replace([np.inf, -np.inf], np.nan).fillna(0.0)


def ml_confidence(t: pd.DataFrame, X: pd.DataFrame) -> np.ndarray:
    """Walk-forward: for each year from 2020 the model is trained only on earlier trades. Label: the trade made money."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    p = np.full(len(t), np.nan); y = (t.r_v14_now > 0).astype(int).values; yr = t.t_in.dt.year.values
    for Y in range(int(TRAIN_END[:4]), int(yr.max()) + 1):
        tr, te = yr < Y, yr == Y
        if tr.sum() < 200 or not te.any():
            continue
        sc = StandardScaler().fit(X[tr]); mdl = LogisticRegression(max_iter=500, C=0.5).fit(sc.transform(X[tr]), y[tr])
        p[te] = mdl.predict_proba(sc.transform(X[te]))[:, 1]
        cut = np.median(mdl.predict_proba(sc.transform(X[tr]))[:, 1]); p[te] = p[te] - cut   # >0 means above the usual
    return p


def lots(risk_px: float, budget: float) -> float:
    """MT5 lots the EA would use: risk budget over the stop, rounded down to 0.01; 0.01 kept only if it risks at most
    1.5 x the budget (CMixEngine::Lot), else skipped (0)."""
    lot = np.floor(budget / (risk_px * 100.0) * 100.0) / 100.0
    if lot >= 0.01:
        return lot
    return 0.01 if risk_px * 1.0 <= 1.5 * budget else 0.0


def money(t: pd.DataFrame, col: str, grid: bool) -> pd.DataFrame:
    risk_px = (t.entry - t.stop).abs().values
    if grid:   # each leg gets a third of the budget; the basket can never risk more than one normal trade
        lot = np.array([lots(r, RISK_USD / 3) for r in risk_px]) * 3
    else:
        lot = np.array([lots(r, RISK_USD) for r in risk_px])
    t_out = pd.to_datetime(t.t_in) + pd.to_timedelta(t["min_" + col[2:]], unit="m")
    return pd.DataFrame(dict(t_out=t_out.values, usd=t[col].values * risk_px * lot * 100.0, taken=lot > 0))


def summary(t: pd.DataFrame, col: str, grid: bool, since: str | None = None) -> dict:
    d = t if since is None else t[t.t_in >= since]
    if not len(d):
        return dict(trades=0)
    r = d[col]; mo = money(d, col, grid); mo = mo[mo.taken].sort_values("t_out"); eq = mo.usd.cumsum()
    day = mo.groupby(mo.t_out.dt.normalize()).usd.sum()
    w, ls = r[r > 0], r[r <= 0]
    return dict(trades=int(len(d)), win=round(float((r > 0).mean()), 3), avg_win_r=round(float(w.mean()), 3) if len(w) else None,
                avg_loss_r=round(float(ls.mean()), 3) if len(ls) else None, r=round(float(r.mean()), 3), total_r=round(float(r.sum()), 1),
                r_2009_2017=round(float(r[d.t_in < "2018-01-01"].mean()), 3) if (d.t_in < "2018-01-01").any() else None,
                r_2018_on=round(float(r[d.t_in >= "2018-01-01"].mean()), 3) if (d.t_in >= "2018-01-01").any() else None,
                usd_10k=round(float(mo.usd.sum()), 0), taken_10k=int(len(mo)), max_dd_usd=round(float((eq.cummax() - eq).max()), 0) if len(eq) else 0.0,
                worst_day_usd=round(float(day.min()), 0) if len(day) else 0.0, avg_minutes=round(float(d["min_" + col[2:]].mean()), 0))


def main(path, out_dir=None):
    import live_gates as L
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path)
    ev = Path(L.EVENTS)
    if not ev.exists():   # the full news file lives outside the repo; fall back to US jobs reports (first Friday, 08:30 New York)
        nfp = [pd.Timestamp(f"{d.date()} 08:30", tz="America/New_York").tz_convert("UTC").tz_localize(None)
               for p in pd.period_range(m.index[0], m.index[-1], freq="M") for d in [next(x for x in pd.date_range(p.start_time, p.end_time) if x.dayofweek == 4)]]
        ev = out / "events_fallback.csv"; pd.DataFrame(dict(event_utc=nfp)).to_csv(ev, index=False)
    gs, ge = L.gates(m, events_csv=str(ev), extended=True); closed = N.closed_mask(m, gs, ge)
    o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values
    print("bars", len(m), m.index[0], m.index[-1], flush=True)
    rows = []
    for name, sig in strategies(m).items():
        base = N.trades(m, closed, sig, SPREAD)
        a_bar = np.searchsorted(idx, base.t_in.values); look = sig.set_index("ei")
        for j, row in base.reset_index(drop=True).iterrows():
            a = int(a_bar[j]); sg = look.loc[a] if a in look.index else None
            if isinstance(sg, pd.DataFrame):
                sg = sg.iloc[0]
            if sg is None:
                continue
            side = 1 if row.side == "buy" else -1; entry, stop = float(row.entry), float(row.stop)
            risk = abs(entry - stop)
            tgt = float(sg.tgt_px) if np.isfinite(sg.tgt_px) else (entry + side * float(sg.tgt_r) * risk if np.isfinite(sg.tgt_r) else np.nan)
            x = min(int(sg.xi), len(idx) - 1)
            rec = dict(strategy=name, t_in=row.t_in, side=row.side, entry=entry, stop=stop, r_research=float(row.r))
            for vn, v in VARIANTS.items():
                r, b, legs = manage(o, h, l, a, x, side, entry, stop, tgt, v)
                rec["r_" + vn] = r; rec["min_" + vn] = (idx[b] - idx[a]) / np.timedelta64(1, "m"); rec["legs_" + vn] = legs
            rec["t_out"] = row.t_out
            rows.append(rec)
        print(name, len(base), "trades", flush=True)
    t = pd.DataFrame(rows).sort_values("t_in").reset_index(drop=True)
    X = features(m, t); t["conf"] = ml_confidence(t, X)
    res = {"data": dict(first=str(m.index[0]), last=str(m.index[-1]), source="OANDA XAU_USD M1 (Hugging Face bunqi/OANDA_XAUUSD_Gold)"),
           "check_same_entries": dict(mean_abs_diff_r=round(float((t.r_v14_now - t.r_research).abs().mean()), 4))}
    hi = t[t.t_in >= TRAIN_END]; conf = hi[hi.conf > 0]
    for vn, v in VARIANTS.items():
        col = "r_" + vn; grid = bool(v[6])
        res[vn] = {"all": summary(t, col, grid), "since_2020": summary(hi, col, grid), "since_2020_high_conf": summary(conf, col, grid),
                   "last_30_days": summary(t, col, grid, "2026-11-11"), "per_strategy_since_2020": {s: summary(hi[hi.strategy == s], col, grid) for s in t.strategy.unique()}}
        if grid:
            res[vn]["legs_used"] = {str(k): int(n) for k, n in t["legs_" + vn].value_counts().sort_index().items()}
    td = t[t.t_in.dt.strftime("%Y-%m-%d") == TODAY]
    res["today"] = td.assign(t_in=td.t_in.astype(str))[["strategy", "t_in", "side", "entry", "stop", "conf"] + ["r_" + v for v in VARIANTS] + ["min_" + v for v in VARIANTS]].round(3).astype(str).to_dict("records")
    (out / "quick-wins-2026-12-11.json").write_text(json.dumps(res, indent=1, default=str))
    t.round({c: 4 for c in t.columns if c.startswith(("r_", "conf", "min_"))}).to_csv(out / "quick-wins-trades-2009-2026.csv", index=False)
    keys = ["trades", "win", "avg_win_r", "avg_loss_r", "r", "usd_10k", "max_dd_usd", "worst_day_usd", "avg_minutes"]
    print("TABLE", keys)
    for vn in VARIANTS:
        for part in ("all", "since_2020", "since_2020_high_conf", "last_30_days"):
            print("ROW", vn, part, [res[vn][part].get(k) for k in keys])
        for sname, d in res[vn]["per_strategy_since_2020"].items():
            print("STRAT", vn, sname, [d.get(k) for k in keys])
        for sname in t.strategy.unique():
            d = summary(conf[conf.strategy == sname], "r_" + vn, bool(VARIANTS[vn][6]))
            print("STRAT_CONF", vn, sname, [d.get(k) for k in keys])
        if "legs_used" in res[vn]:
            print("LEGS", vn, res[vn]["legs_used"])
    for y in range(2020, 2027):
        d = summary(conf[conf.t_in.dt.year == y], "r_v14_now", False); g = summary(conf[conf.t_in.dt.year == y], "r_grid3_trail", True)
        for sname in t.strategy.unique():
            c = conf[(conf.t_in.dt.year == y) & (conf.strategy == sname)]; a = hi[(hi.t_in.dt.year == y) & (hi.strategy == sname)]
            print("YEAR_STRAT", y, sname, "all", [summary(a, "r_v14_now", False).get(k) for k in ("trades", "r", "usd_10k")],
                  "conf", [summary(c, "r_v14_now", False).get(k) for k in ("trades", "r", "usd_10k")])
        print("YEAR_CONF", y, [d.get(k) for k in keys], "grid", [g.get(k) for k in ("r", "usd_10k", "max_dd_usd")])
    print("today", json.dumps(res["today"], indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
