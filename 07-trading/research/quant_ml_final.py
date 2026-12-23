"""A517: one combined quant + ML gold bot from every untested idea (22 Dec 2026). Akhil: "make one final quant and ML
brain human bot which can make money".

Base: v1.8's trade list (its setups, ML tree gate and brain unchanged). Layers, each pre-declared here before the run and
each chosen or fitted only on earlier data (quarterly walk-forward from 2017, 5-day embargo):
  Q1 wild-gold skip (PR 129 finding, inventory item): skip Donchian H1 and Pullback M15 when D1 volatility / its 100-day
     median is above a cut picked each quarter on earlier trades from {1.25, 1.5, 1.75, 2.0, off}.
  Q2 regime gate (human-quant table): each setup x volatility tercile (cut points from training) x D1 EMA50 side; a cell
     is traded only if its earlier trades averaged > 0 R after double costs, or it has fewer than 30 earlier trades.
  Q3 setup retirement: a setup whose last 2 years averaged < 0 R after double costs trades at half size.
  Q4 loss pause: after 3 losing trades in a row (by close time, account wide) no new entries for 24 h.
  Q5 max 3 new trades a server day (inventory item, from the reels).
  M1 multi-timeframe ML: the 21 A514 inputs plus H1/H4/D1 RSI14, Bollinger width, EMA20 slope in ATR, and the M15/D1
     ATR ratio; LightGBM predicts R after double costs; a trade is skipped only if the prediction is below -0.10 R.
  C1 combined quant + ML: Q2 + Q3 + M1.  C2: Q1 + Q3 + Q4.
Out of sample 2017 to Dec 2026 (all data), fixed $10K, double costs, account rails unchanged. Luck test for the best
version: 20 runs that drop the same number of trades at random (and, if it uses M1, 5 label shuffles).
Usage (from 07-trading): python3 research/quant_ml_final.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import gr_infer as GI  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import meta_brain_v2 as MB2  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

MAIN = BS.MAIN
WILD = ("Donchian H1", "Pullback M15")
MTF = ["rsi_h1", "rsi_h4", "rsi_d1", "bbw_h1", "bbw_h4", "bbw_d1", "slope_h1", "slope_h4", "slope_d1", "atr_m15_d1"]


def mtf_features(m, t):
    ti = pd.DatetimeIndex(t.t_in); s = t.side.values.astype(float)
    for rule, tag, dt in (("1h", "h1", "1h"), ("4h", "h4", "4h"), ("1D", "d1", "1D")):
        b = GI.tf_bars(m, rule); c = b.close
        d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
        bbw = c.rolling(20).std() / c.rolling(20).mean()
        pc = c.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean()
        e = c.ewm(span=20, adjust=False).mean(); slope = (e - e.shift(5)) / atr
        for nm, ser in (("rsi", rsi), ("bbw", bbw), ("slope", slope)):
            ser = ser.copy(); ser.index = ser.index + pd.Timedelta(dt)              # known once the bar has closed
            v = ser.reindex(ti, method="ffill").values
            t[f"{nm}_{tag}"] = (v - 50) * s if nm == "rsi" else (v * s if nm == "slope" else v)
        if tag == "d1":
            ad = atr.copy(); ad.index = ad.index + pd.Timedelta(dt); ad_v = ad.reindex(ti, method="ffill").values
    b = GI.tf_bars(m, "15min"); pc = b.close.shift()
    a15 = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean(); a15.index = a15.index + pd.Timedelta("15min")
    t["atr_m15_d1"] = a15.reindex(ti, method="ffill").values / ad_v
    return t.replace([np.inf, -np.inf], np.nan)


def quarters(t):
    for qs in pd.date_range(MB.FIRST_TEST, t.t_in.max(), freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3)
        tr = np.flatnonzero(t.t_out.values < np.datetime64(qs - MB.EMBARGO))
        te = np.flatnonzero((t.t_in.values >= np.datetime64(qs)) & (t.t_in.values < np.datetime64(qe)))
        if len(te) and len(tr) >= 500:
            yield qs, tr, te


def q1_wild(t):
    keep = np.ones(len(t), bool); w = np.isin(t.name.values, WILD); vr = t.vol_ratio.values; r = t.r_stress.values
    for _, tr, te in quarters(t):
        best, bv = None, -1e18
        for cut in (1.25, 1.5, 1.75, 2.0, None):
            k = ~(w[tr] & (vr[tr] > cut)) if cut else np.ones(len(tr), bool)
            v = float((r[tr] * t.w.values[tr])[k].sum())
            if v > bv + 1e-9:
                best, bv = cut, v
        if best:
            keep[te] = ~(w[te] & (vr[te] > best))
    return keep


def q2_regime(t):
    keep = np.ones(len(t), bool); r = t.r_stress.values; vr = t.vol_ratio.values; side = (t.ema_d1_side.values > 0).astype(int); nm = t.name.values
    for _, tr, te in quarters(t):
        c1, c2 = np.nanquantile(vr[tr], [1 / 3, 2 / 3])
        def cell(ix):
            return [f"{nm[i]}|{int(np.digitize(vr[i], [c1, c2])) if vr[i] == vr[i] else -1}|{side[i]}" for i in ix]
        ct = pd.DataFrame({"c": cell(tr), "r": r[tr]}).groupby("c").r.agg(["mean", "count"])
        bad = set(ct[(ct["mean"] <= 0) & (ct["count"] >= 30)].index)
        keep[te] = [c not in bad for c in cell(te)]
    return keep


def q3_retire(t):
    mult = np.ones(len(t)); r = t.r_stress.values; nm = t.name.values; tout = t.t_out.values
    for qs, tr, te in quarters(t):
        recent = tr[tout[tr] >= np.datetime64(qs - pd.DateOffset(years=2))]
        g = pd.Series(r[recent]).groupby(nm[recent]).mean()
        low = set(g[g < 0].index); mult[te] = np.where(np.isin(nm[te], list(low)), 0.5, 1.0)
    return mult


def q4_pause(t):
    keep = np.ones(len(t), bool); closes = t[["t_out", "r_stress"]].sort_values("t_out"); streak = 0; pause_until = []
    for to, rv in zip(closes.t_out.values, closes.r_stress.values):
        streak = streak + 1 if rv <= 0 else 0
        if streak >= 3:
            pause_until.append((to, to + np.timedelta64(24, "h"))); streak = 0
    if pause_until:
        a = np.array([p[0] for p in pause_until]); b = np.array([p[1] for p in pause_until]); tin = t.t_in.values
        j = np.searchsorted(a, tin, "right") - 1
        keep = ~((j >= 0) & (tin < b[np.maximum(j, 0)]))
    keep[t.t_in.values < np.datetime64(MB.FIRST_TEST)] = True
    return keep


def q5_cap(t):
    day = t.t_in.dt.normalize(); rank = t.groupby(day).cumcount().values
    return (rank < 3) | (t.t_in.values < np.datetime64(MB.FIRST_TEST))


def m1_ml(t, cols, shuffle_labels=None):
    keep = np.ones(len(t), bool); X = t[cols].fillna(0.0).values
    X = np.hstack([X, np.stack([(t.name.values == s).astype(float) for s in sorted(t.name.unique())], axis=1)])
    r = t.r_stress.values; rng = np.random.default_rng(shuffle_labels) if shuffle_labels is not None else None
    for _, tr, te in quarters(t):
        rtr = r[tr] if rng is None else rng.permutation(r[tr])
        p, _ = MB2.score("LightGBM return", X[tr], rtr, X[te]); keep[te] = p >= -0.10
    return keep


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = mtf_features(m, MB.extra_features(BF.features(m, v18), ngs, nge)); cols = MB.NUM + MTF
    print("MTF nan share", {c: round(float(t[c].isna().mean()), 3) for c in MTF}, flush=True)
    k1, k2, mu3, k4, k5, km = q1_wild(t), q2_regime(t), q3_retire(t), q4_pause(t), q5_cap(t), m1_ml(t, cols)
    oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST)
    on = lambda k: np.where(oos, k, True)                                       # noqa: E731
    one = np.ones(len(t))
    variants = {"v1.8": (np.ones(len(t), bool), one), "Q1 wild-gold skip": (on(k1), one), "Q2 regime gate": (on(k2), one),
                "Q3 setup retirement (half size)": (np.ones(len(t), bool), np.where(oos, mu3, 1.0)), "Q4 pause after 3 losses": (k4, one),
                "Q5 max 3 trades a day": (k5, one), "M1 multi-timeframe ML": (on(km), one),
                "C1 regime gate + retirement + ML": (on(k2 & km), np.where(oos, mu3, 1.0)),
                "C2 wild-gold + retirement + loss pause": (on(k1) & k4, np.where(oos, mu3, 1.0))}
    res = {"periods": BS.PERIODS, "features_ml": cols, "variants": {}}; lists = []
    for nm, (kp, mu) in variants.items():
        sel = t.assign(w=t.w * mu)[kp & (t.t_in.values >= np.datetime64("2016-01-01"))]
        r, d = BS.account(nm, sel)
        r["skipped_oos"] = int((~kp & oos).sum())
        r["skipped_r_stress"] = round(float(t.r_stress.values[~kp & oos].mean()), 4) if (~kp & oos).any() else None
        print("SKIP", nm, r["skipped_oos"], r["skipped_r_stress"], flush=True)
        res["variants"][nm] = r; lists.append(d)
    b0 = res["variants"]["v1.8"][MAIN]
    cands = [n for n in variants if n != "v1.8"]
    best = max(cands, key=lambda n: res["variants"][n][MAIN]["usd_stress"]); b1 = res["variants"][best][MAIN]
    res["verdict"] = dict(best=best, beats_profit=bool(b1["usd_stress"] > b0["usd_stress"]), beats_dd=bool(b1["max_dd"] < b0["max_dd"]),
                          ship=bool(b1["usd_stress"] > b0["usd_stress"] and b1["max_dd"] < b0["max_dd"]),
                          winners=[n for n in cands if res["variants"][n][MAIN]["usd_stress"] > b0["usd_stress"] and res["variants"][n][MAIN]["max_dd"] < b0["max_dd"]])
    print("VERDICT", res["verdict"], flush=True)
    kp, mu = variants[best]; nskip = int((~kp & oos).sum()); rng = np.random.default_rng(11); null = []
    for _ in range(20):                                                          # same number of trades dropped at random
        k = np.ones(len(t), bool)
        if nskip:
            k[rng.choice(np.flatnonzero(oos), nskip, replace=False)] = False
        a = LA.account_fixed(t.assign(w=t.w * mu)[k & (t.t_in.values >= np.datetime64("2016-01-01"))].sort_values("t_in").reset_index(drop=True))
        null.append(round(float(LA.block(a[(a.skip == "") & (a.t_in >= "2017-01-01")]).get("usd_stress", 0)), 0))
    res["random_drop_usd_stress"] = dict(real=b1["usd_stress"], random=null, share_random_at_least_real=round(float(np.mean([x >= b1["usd_stress"] for x in null])), 2))
    print("RANDOMDROP", res["random_drop_usd_stress"], flush=True)
    if "ML" in best:
        sh = []
        for sd in range(5):
            ks = m1_ml(t, cols, shuffle_labels=sd); kk = on(ks & (k2 if best.startswith("C1") else True))
            a = LA.account_fixed(t.assign(w=t.w * mu)[kk & (t.t_in.values >= np.datetime64("2016-01-01"))].sort_values("t_in").reset_index(drop=True))
            sh.append(round(float(LA.block(a[(a.skip == "") & (a.t_in >= "2017-01-01")]).get("usd_stress", 0)), 0))
        res["label_shuffle_usd_stress"] = dict(real=b1["usd_stress"], shuffled=sh); print("SHUFFLE", sh, flush=True)
    (out / "quant-ml-final-2026-12-22.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(lists, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "quant-ml-final-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
