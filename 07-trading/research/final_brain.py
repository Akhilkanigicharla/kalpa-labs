"""A582 (25 Dec 2026): the final gold brain from every idea Akhil sent (list: /mnt/project-files/gold-bot/
gold-ideas-list-2026-12-25.xlsx). Akhil, 25 Dec: "use everything and build final ml brain ... fast and well".

Same entries as the demo (v1.8 setup list, 2016-2026, fixed $10K, OANDA 1-minute, $0.20 an ounce on every new exit; up to
10 a day, none forced). The brain chooses, per trade, from what is known at entry (research/final_features.py):
  exit: R = only exits that keep Akhil's rule (A his rule; C +0.5R -> entry + costs then the trade's own exit;
        D +0.5R -> entry + costs, +1.5R -> +0.5R); F = the same plus v2.2 (breaks his rule on some trades).
        One LightGBM regressor per exit predicts R; the highest is taken.
  size: LightGBM p(win) under the chosen exit -> 1.5x lot if > 0.5, else 0.5x (the v2.4 lot sizer rule).
Configs: base inputs (the 10 the EA uses now), base + each idea group alone, base + all groups.
Honesty (the 20 quant mistakes): walk-forward (test year Y trains only on trades closed before 1 Jan Y), selection years
2018-2024 only; 2025-01-01 to the end is the untouched final period, scored once per finalist and never used to choose;
double costs; every version tried is counted; losers, losing years, worst drop and rule-breaking trades shown.
Akhil's rules are fixed in every version, not chosen by the brain: +0.5R -> stop at entry + costs then trailing (exits
A/C/D; v2.2 only in the F option), and his 25 Dec rule "you can't close a trade in loss" (research/no_loss_close.py:
the setup's own exit closes only at entry + $0.10/oz or better, else the stop decides; gap and news slippage included).
Usage (from 07-trading): python3 research/final_brain.py /tmp/oanda_m1.parquet /tmp/oanda_m1_vol.parquet. Research only. Demo only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exit_brain as EB  # noqa: E402
import exit_brain_export as EX  # noqa: E402
import exits_v23 as X  # noqa: E402
import final_features as FF  # noqa: E402
import no_loss_close as NL  # noqa: E402

FINAL = np.datetime64("2025-01-01")
N_ = np.nan
X.VARIANTS["C"] = (.5, .05, N_, 0, N_, 0, N_, 0, N_, 0)
X.VARIANTS["D"] = (.5, .05, 1.5, .5, N_, 0, N_, 0, N_, 0)
EXITS = {"A": EB.A_NAME, "B": EB.B_NAME, "C": "C", "D": "D"}
PRM = dict(n_estimators=200, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=7)


def fit_pick(F, R, allowed, tr, te):
    import lightgbm as lgb
    pred = np.column_stack([lgb.LGBMRegressor(**PRM).fit(F[tr], R[k][tr]).predict(F[te]) for k in allowed])
    pin = np.column_stack([lgb.LGBMRegressor(**PRM).fit(F[tr], R[k][tr]).predict(F[tr]) for k in allowed])
    return pred.argmax(axis=1), pin.argmax(axis=1)


def fit_size(F, r_tr, tr, te):
    import lightgbm as lgb
    m = lgb.LGBMClassifier(**PRM).fit(F[tr], (r_tr > 0).astype(int), sample_weight=np.abs(r_tr) + 1e-3)
    return np.where(m.predict_proba(F[te])[:, 1] > 0.5, 1.5, 0.5)


def system(F, R, P, E, allowed, spans, sized=True):
    n = len(next(iter(R.values()))); r = np.full(n, np.nan); p = np.zeros(n); e = np.empty(n, dtype="datetime64[ns]"); size = np.ones(n)
    pick = np.full(n, -1)
    for tr, te in spans:
        if len(allowed) == 1:
            pk, pin = np.zeros(te.sum(), int), np.zeros(tr.sum(), int)
        else:
            pk, pin = fit_pick(F, R, allowed, tr, te)
        idx = np.flatnonzero(te); pick[idx] = pk
        for j, k in enumerate(allowed):
            s = idx[pk == j]; r[s] = R[k][s]; p[s] = P[k][s]; e[s] = E[k][s]
        if sized:
            r_tr = np.array([R[allowed[q]][i] for q, i in zip(pin, np.flatnonzero(tr))])
            size[idx] = fit_size(F, r_tr, tr, te)
    return r, p, e, size, pick


def stats(t, r, p, e, size, mask):
    lotk = t.risk_px.values * t.lot.values * 100.0
    usd = (r * size * lotk)[mask]; c2 = usd - (20.0 * t.lot.values * size)[mask]
    s = pd.Series(usd, index=pd.DatetimeIndex(e[mask])).sort_index(); eq = s.cumsum().values
    yrs = pd.Series(c2, index=t.t_in.dt.year.values[mask]).groupby(level=0).sum()
    return dict(trades=int(mask.sum()), win=round(float((r[mask] > 0).mean()), 3), usd=round(float(usd.sum())), usd_cost2=round(float(c2.sum())),
                max_dd=round(float((np.maximum.accumulate(eq) - eq).max())) if len(eq) else 0, losing_years=int((yrs < 0).sum()),
                losers=int((r[mask] < 0).sum()), breaks_rule=int(((p >= 0.5) & (r < 0))[mask].sum()),
                by_year={int(k): round(float(v)) for k, v in yrs.items()})


def main(path, vol_path=None):
    import live_gates as L
    from winner_anatomy import utc_to_srv
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = X.atr_m15(m)
    vol = None
    if vol_path:
        v = pd.read_parquet(vol_path); vol = pd.Series(v.vol.values, index=utc_to_srv(pd.DatetimeIndex(v.time_utc).tz_localize(None)))
        vol = vol[~vol.index.duplicated()]
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True); t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    R, P, E = {}, {}, {}; slip = NL.slip_array(m.index)          # A583: his rule, no bot close in loss, gaps + slippage
    for k, nm in EXITS.items():
        v = np.array(X.VARIANTS[nm], dtype=np.float64)
        res = [NL.manage2(o, h, l, slip, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]),
                          float(t.r.iat[j]), v, X.SPREAD, True, NL.BUF) for j in range(len(t))]
        r, ei, pk = (np.array(z) for z in list(zip(*res))[:3])
        R[k], P[k] = r, pk; E[k] = idx[ei.astype(int)].astype("datetime64[ns]")
    names = sorted(t.name.unique())
    base = EB.features(m, atr, t, a, s, R["A"], R["B"], E["A"], E["B"])[EX.FEATS].copy()
    base["setup"] = t.name.map({n: i for i, n in enumerate(names)}).astype(float)
    news = pd.read_csv(HERE / "validation" / "gold-news-tone-gdelt-2017-2026.csv")
    cot = pd.read_csv(HERE / "validation" / "cot-gold-managed-money-2006-2026.csv")
    G = FF.build(m, vol, t, s, t.t_out.values.astype("datetime64[ns]"), t.r.values, news, cot)
    print("FEATURES", json.dumps({c: round(float(G[c].notna().mean()), 3) for c in G.columns}), flush=True)
    # look-ahead check: rebuild 12 random trades' inputs from prices cut at their entry minute
    rng = np.random.default_rng(3); chk = rng.choice(len(t), size=12, replace=False); bad = 0
    for j in chk:
        cut = m[m.index < t.t_in.iat[j]]
        g1 = FF.build(cut, None if vol is None else vol[vol.index < t.t_in.iat[j]], t.iloc[[j]].reset_index(drop=True), s[[j]],
                      t.t_out.values.astype("datetime64[ns]")[[j]], t.r.values[[j]], news, cot)
        cols = [c for c in G.columns if not c.startswith("ps_") and not c.startswith("vw_")]
        a1, b1 = g1[cols].values[0].astype(float), G[cols].values[j].astype(float)
        diff = [c for c, u, w in zip(cols, np.nan_to_num(a1, nan=-9), np.nan_to_num(b1, nan=-9)) if abs(u - w) > 1e-6]
        bad += int(bool(diff)); print("LOOKAHEAD_DIFF", j, str(t.t_in.iat[j]), diff, flush=True) if diff else None
    print("LOOKAHEAD_CHECK trades", len(chk), "mismatches", bad, flush=True)
    closed = np.max(np.vstack([E[k] for k in EXITS]), axis=0); tin = t.t_in.values
    sel = [(closed < np.datetime64(f"{y}-01-01"), (tin >= np.datetime64(f"{y}-01-01")) & (tin < np.datetime64(f"{y + 1}-01-01")))
           for y in range(2018, 2025)]
    selmask = (tin >= np.datetime64("2018-01-01")) & (tin < FINAL); finmask = tin >= FINAL
    configs = {"base (EA inputs now)": []}
    for g, cols in FF.GROUPS.items():
        configs["base + " + g] = cols
    configs["base + all groups"] = [c for cols in FF.GROUPS.values() for c in cols]
    tried = 0; res = {}
    ref = system(base.values, R, P, E, ["A"], sel, sized=False); print("ROW SEL his rule alone, normal lots", json.dumps(stats(t, *ref[:4], selmask)), flush=True)
    dem = system(base.values, R, P, E, ["A", "B"], sel); print("ROW SEL demo v2.4 (exit A/B + sizer, base)", json.dumps(stats(t, *dem[:4], selmask)), flush=True)
    for name, cols in configs.items():
        F = pd.concat([base, G[cols]], axis=1).values
        for sysname, allowed in (("R keeps his rule", ["A", "C", "D"]), ("F may use v2.2", ["A", "B", "C", "D"])):
            out = system(F, R, P, E, allowed, sel); tried += 1
            st = stats(t, *out[:4], selmask); res[(name, sysname)] = st["usd_cost2"]
            print("ROW SEL", sysname, "|", name, json.dumps(st), flush=True)
    print("VERSIONS_TRIED_ON_SELECTION_YEARS", tried + 2, flush=True)
    # finalists chosen on selection years only, then scored once on the untouched final period
    fin_spans = [(closed < FINAL, finmask)]
    for sysname, allowed in (("R keeps his rule", ["A", "C", "D"]), ("F may use v2.2", ["A", "B", "C", "D"])):
        best = max(configs, key=lambda c: res[(c, sysname)]); cols = configs[best]
        F = pd.concat([base, G[cols]], axis=1).values; out = system(F, R, P, E, allowed, fin_spans)
        print("ROW FINAL", sysname, "| chosen on 2018-2024:", best, json.dumps(stats(t, *out[:4], finmask)), flush=True)
        print("PICK_SHARE", sysname, json.dumps({allowed[q]: int((out[4][finmask] == q).sum()) for q in range(len(allowed))}), flush=True)
    for label, allowed, sized in (("his rule alone, normal lots", ["A"], False), ("demo v2.4 (exit A/B + sizer, base)", ["A", "B"], True)):
        out = system(base.values, R, P, E, allowed, fin_spans, sized=sized)
        print("ROW FINAL", label, json.dumps(stats(t, *out[:4], finmask)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
