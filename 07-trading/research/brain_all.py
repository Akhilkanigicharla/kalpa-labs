"""A491: one ML brain check in front of every gold-bot entry (12 Dec 2026), asked by Akhil ("before taking trade ml brain
must be price right"). The four lower-timeframe members (Donchian H1/M30, pullback M15/M5) already have the A443 tree
gate; this covers every other strategy that v1.4 runs, plus the new VWAP fail M5 setup.

Model: one logistic regression over 8 price inputs taken at the moment of entry from the last closed 5-minute bar, plus
a flag per setup. Walk-forward: each year from 2016 is scored by a model trained only on earlier trades. A trade is
taken when its probability is at least the setup's own cut. The final model (all trades) is written to
ea/phase5/EA_XAUUSD/Execution/CBrainAll.mqh so the EA computes exactly the same thing.

Labels: the research trade lists in research/validation (MetaQuotes-Demo history). Inputs: OANDA 1-minute prices.
Usage (from 07-trading): python3 research/brain_all.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
V = HERE / "validation"
MQH = HERE.parent / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CBrainAll.mqh"
FIRST_TEST = 2016
CLIP = 10.0
FEATURES = ["hour_sin", "hour_cos", "stop_atr", "trend", "mom", "atr_ratio", "day_range", "buy"]
# EA strategy index -> (name, trade list, filter on the list's strategy column or None, v1.4 weight)
SETUPS = {
    12: ("MSNR fresh_v long H12", "all-timeframes-brain-trades-2009-2026.csv", "12h buy", 1.0),
    21: ("Donchian H4", "all-timeframes-brain-trades-2009-2026.csv", "Donchian H4", 1.0),
    22: ("News drift", "all-timeframes-brain-trades-2009-2026.csv", "News drift", 1.0),
    27: ("Williams breakout", "world-cup-williams-trades-2009-2026.csv", None, 1.0),
    28: ("Volume profile H1", "volume-profile-tpo-trades-2009-2026.csv", None, 1.0),
    29: ("EMT M5", "exhaustion-mean-trades-2009-2026.csv", None, 1.0),
    30: ("Order block strong", "ob-strength-strong-trades-2009-2026.csv", None, 1.0),
    32: ("VWAP fail M5", "vwap-breakout-fail-trades-2009-2026.csv", None, 1.0),
}
RULES = ("base_rate", "median", "q25")      # cut = the setup's training win rate, its median p, or its lowest quarter of p


def trades() -> pd.DataFrame:
    out = []
    for i, (name, f, filt, w) in SETUPS.items():
        t = pd.read_csv(V / f, parse_dates=["t_in", "t_out"])
        if filt is not None:
            t = t[t.strategy == filt]
        out.append(t[["t_in", "t_out", "side", "entry", "stop", "r"]].assign(setup=i, name=name, w=w))
    t = pd.concat(out, ignore_index=True).sort_values("t_in").reset_index(drop=True)
    return t[(t.entry - t.stop).abs() > 0]


def m5(m: pd.DataFrame) -> pd.DataFrame:
    """5-minute bars on the server clock and the series the EA rebuilds from its own M5 history."""
    f = m.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    pc = f.close.shift(1); tr = pd.concat([f.high - f.low, (f.high - pc).abs(), (f.low - pc).abs()], axis=1).max(axis=1)
    tr.iloc[0] = f.high.iloc[0] - f.low.iloc[0]
    f["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()                    # Wilder ATR(14)
    f["ema"] = f.close.ewm(span=50, adjust=False).mean()                     # EMA(50)
    f["mom"] = f.close - f.close.shift(12)
    f["atr_mean"] = f.atr.rolling(5760, min_periods=500).mean()              # 20 trading days of M5
    d = f.index.normalize()
    f["dhi"] = f.high.groupby(d).cummax(); f["dlo"] = f.low.groupby(d).cummin()
    return f


def features(f: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Inputs at entry, from the last M5 bar that had closed by t_in (bar start <= t_in - 5 min)."""
    k = np.searchsorted(f.index.values, (t.t_in - pd.Timedelta("5min")).values, "right") - 1
    ok = k >= 0; k = np.clip(k, 0, len(f) - 1)
    s = np.where(t.side == "buy", 1.0, -1.0); a = f.atr.values[k]; hr = t.t_in.dt.hour + t.t_in.dt.minute / 60
    x = pd.DataFrame(dict(hour_sin=np.sin(2 * np.pi * hr / 24), hour_cos=np.cos(2 * np.pi * hr / 24), stop_atr=(t.entry - t.stop).abs().values / a,
                          trend=s * (f.close.values[k] - f.ema.values[k]) / a, mom=s * f.mom.values[k] / a, atr_ratio=a / f.atr_mean.values[k],
                          day_range=(f.dhi.values[k] - f.dlo.values[k]) / a, buy=s), index=t.index)
    x = x.replace([np.inf, -np.inf], np.nan).clip(-CLIP, CLIP)
    x.loc[~ok] = np.nan
    return x


def design(x: pd.DataFrame, setup: pd.Series) -> np.ndarray:
    oh = np.stack([(setup.values == i).astype(float) for i in SETUPS], axis=1)
    return np.hstack([x[FEATURES].values, oh])


def fit(X, y):
    from sklearn.linear_model import LogisticRegression
    mu = X.mean(axis=0); sd = X.std(axis=0); sd[sd == 0] = 1.0
    mdl = LogisticRegression(max_iter=1000, C=0.5).fit((X - mu) / sd, y)
    return mu, sd, mdl.coef_[0], float(mdl.intercept_[0])


def prob(X, mu, sd, w, b):
    return 1.0 / (1.0 + np.exp(-(((X - mu) / sd) @ w + b)))


def cuts(p, setup, y) -> dict:
    out = {}
    for i in SETUPS:
        sel = setup == i
        if sel.sum() < 20:
            out[i] = dict(base_rate=0.0, median=0.0, q25=0.0); continue
        out[i] = dict(base_rate=float(y[sel].mean()), median=float(np.median(p[sel])), q25=float(np.quantile(p[sel], 0.25)))
    return out


def walk_forward(t: pd.DataFrame, X: np.ndarray) -> pd.DataFrame:
    y = (t.r.values > 0).astype(int); yr = t.t_in.dt.year.values; st = t.setup.values
    for r in RULES:
        t["keep_" + r] = np.nan
    t["p"] = np.nan
    for Y in range(FIRST_TEST, int(yr.max()) + 1):
        tr, te = yr < Y, yr == Y
        if not te.any():
            continue
        mu, sd, w, b = fit(X[tr], y[tr]); ptr = prob(X[tr], mu, sd, w, b); pte = prob(X[te], mu, sd, w, b); c = cuts(ptr, st[tr], y[tr])
        t.loc[te, "p"] = pte
        for r in RULES:
            t.loc[te, "keep_" + r] = np.array([pte[j] >= c[st[te][j]][r] for j in range(te.sum())], dtype=float)
    return t


def score(d: pd.DataFrame) -> dict:
    if not len(d):
        return dict(trades=0)
    r = d.r; w, l = r[r > 0], r[r <= 0]
    eq = (r * 30.0 * d.w).cumsum()                        # $10K at 0.30% risk x weight, no lot rounding
    return dict(trades=int(len(d)), win=round(float((r > 0).mean()), 3), avg_win=round(float(w.mean()), 3) if len(w) else None,
                avg_loss=round(float(l.mean()), 3) if len(l) else None, r=round(float(r.mean()), 3), usd=round(float(eq.iloc[-1]), 0),
                max_dd=round(float((eq.cummax() - eq).max()), 0))


def write_mqh(mu, sd, w, b, c, rule, block):
    nf = len(mu)
    arr = lambda v: ", ".join(f"{x:.10g}" for x in v)
    setups = list(SETUPS)
    cut_by_i = ", ".join(f"{c[i][rule]:.6f}" for i in setups)
    src = f"""//+------------------------------------------------------------------+
//| CBrainAll.mqh - A491: ML brain check in front of every entry       |
//| Generated by research/brain_all.py (rule: {rule}); do not edit by hand. |
//| One logistic model: 8 price inputs from the last closed M5 bar     |
//| plus a flag per setup. Demo only. Research, not investment advice. |
//+------------------------------------------------------------------+
#ifndef CBRAINALL_MQH
#define CBRAINALL_MQH

#define BA_NF {nf}
#define BA_NS {len(setups)}
const int    BA_SETUP[BA_NS] = {{{", ".join(str(i) for i in setups)}}};
const double BA_CUT[BA_NS]   = {{{cut_by_i}}};
const bool   BA_BLOCK[BA_NS] = {{{", ".join("true" if block[i] else "false" for i in setups)}}};   // false = the brain only watches (its skip lost money in the walk-forward replay)
const double BA_MU[BA_NF]    = {{{arr(mu)}}};
const double BA_SD[BA_NF]    = {{{arr(sd)}}};
const double BA_W[BA_NF]     = {{{arr(w)}}};
const double BA_B            = {b:.10g};

class CBrainAll
{{
public:
   //--- index of strategy i in BA_SETUP, -1 = not a brain-checked setup
   static int Slot(int i) {{ for(int q = 0; q < BA_NS; q++) if(BA_SETUP[q] == i) return q; return -1; }}

   static double Clip(double v) {{ if(!MathIsValidNumber(v)) return 0.0; return MathMax(-{CLIP}, MathMin({CLIP}, v)); }}

   //--- the 8 inputs at server time `ti` from the last closed M5 bar; false = not enough history
   static bool Inputs(datetime ti, int side, double dist, double &x[])
   {{
      MqlRates r[]; ArraySetAsSeries(r, false);
      int n = CopyRates(_Symbol, PERIOD_M5, 1, 6400, r);              // closed bars only, oldest first
      if(n < 600) return false;
      double atr = r[0].high - r[0].low, ema = r[0].close;
      double atrs[]; ArrayResize(atrs, n); atrs[0] = atr;
      for(int k = 1; k < n; k++)
      {{
         double pc = r[k - 1].close;
         double tr = MathMax(r[k].high - r[k].low, MathMax(MathAbs(r[k].high - pc), MathAbs(r[k].low - pc)));
         atr += (tr - atr) / 14.0; atrs[k] = atr;
         ema += (r[k].close - ema) * 2.0 / 51.0;
      }}
      int L = n - 1; if(atr <= 0) return false;
      int m = MathMin(5760, n); double sa = 0; for(int k = n - m; k < n; k++) sa += atrs[k];
      double atr_mean = sa / m;
      double mom = (L >= 12) ? r[L].close - r[L - 12].close : 0.0;
      datetime day = r[L].time - (r[L].time % 86400);
      double hi = -DBL_MAX, lo = DBL_MAX;
      for(int k = L; k >= 0 && r[k].time >= day; k--) {{ hi = MathMax(hi, r[k].high); lo = MathMin(lo, r[k].low); }}
      MqlDateTime t; TimeToStruct(ti, t); double hr = t.hour + t.min / 60.0;
      ArrayResize(x, BA_NF); ArrayInitialize(x, 0.0);
      x[0] = Clip(MathSin(2 * M_PI * hr / 24)); x[1] = Clip(MathCos(2 * M_PI * hr / 24));
      x[2] = Clip(dist / atr); x[3] = Clip(side * (r[L].close - ema) / atr); x[4] = Clip(side * mom / atr);
      x[5] = Clip(atr / atr_mean); x[6] = Clip((hi - lo) / atr); x[7] = side;
      return true;
   }}

   //--- probability that the trade wins, the setup's cut and whether a skip blocks; false = no check possible
   static bool Prob(int i, datetime ti, int side, double dist, double &p, double &cut, bool &block)
   {{
      int q = Slot(i); if(q < 0) return false;
      block = BA_BLOCK[q];
      double x[]; if(!Inputs(ti, side, dist, x)) return false;
      x[8 + q] = 1.0;
      double z = BA_B; for(int f = 0; f < BA_NF; f++) z += BA_W[f] * (x[f] - BA_MU[f]) / BA_SD[f];
      p = 1.0 / (1.0 + MathExp(-z)); cut = BA_CUT[q]; return true;
   }}
}};

#endif
"""
    MQH.write_text(src)


def main(path, out_dir=None):
    import live_gates as L
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); f = m5(m); t = trades()
    x = features(f, t); good = x.notna().all(axis=1) & (t.t_in >= f.index[600])
    t, x = t[good].reset_index(drop=True), x[good].reset_index(drop=True)
    X = design(x, t.setup); t = walk_forward(t, X)
    res = {"data": dict(trades=int(len(t)), first=str(t.t_in.min()), last=str(t.t_in.max()), prices=f"{m.index[0]} to {m.index[-1]}")}
    te = t[t.t_in.dt.year >= FIRST_TEST]
    res["all_setups_no_check"] = score(te)
    for r in RULES:
        res["all_setups_" + r] = score(te[te["keep_" + r] == 1])
    per = {}
    for i, (name, *_rest) in SETUPS.items():
        d = te[te.setup == i]; per[name] = {"no_check": score(d), **{r: score(d[d["keep_" + r] == 1]) for r in RULES}}
    res["per_setup_2016_on"] = per
    yrs = {}
    for y in range(FIRST_TEST, int(te.t_in.dt.year.max()) + 1):
        d = te[te.t_in.dt.year == y]; yrs[y] = {"no_check": score(d), **{r: score(d[d["keep_" + r] == 1]) for r in RULES}}
    res["per_year"] = yrs
    # rule for the EA: the one with the best total R over the walk-forward years
    best = max(RULES, key=lambda r: float(te.r[te["keep_" + r] == 1].sum()))
    res["rule_picked"] = best
    y = (t.r.values > 0).astype(int); mu, sd, w, b = fit(X, y); c = cuts(prob(X, mu, sd, w, b), t.setup.values, y)
    res["final_cut"] = {SETUPS[i][0]: round(c[i][best], 4) for i in SETUPS}
    # the brain blocks a setup only where its skips made money in the walk-forward years; elsewhere it watches and logs
    block = {i: per[SETUPS[i][0]][best].get("usd", 0) > per[SETUPS[i][0]]["no_check"].get("usd", 0) for i in SETUPS}
    res["blocks"] = {SETUPS[i][0]: bool(block[i]) for i in SETUPS}
    v15 = te[(te.setup != 32) & ((te["keep_" + best] == 1) | ~te.setup.map(block).astype(bool))]
    v14 = te[te.setup != 32]
    res["v14_no_vwap_fail"] = score(v14); res["v15_brain_blocks_where_it_helped"] = score(v15)
    res["per_year_v14_v15"] = {y: (score(v14[v14.t_in.dt.year == y]), score(v15[v15.t_in.dt.year == y])) for y in range(FIRST_TEST, int(te.t_in.dt.year.max()) + 1)}
    write_mqh(mu, sd, w, b, c, best, block)
    keys = ["trades", "win", "avg_win", "avg_loss", "r", "usd", "max_dd"]
    t.to_csv(out / "brain-all-trades-2009-2026.csv", index=False)
    (out / "brain-all-2026-12-12.json").write_text(json.dumps(res, indent=1, default=str))
    print("RULE_PICKED", best, "FINAL_CUT", res["final_cut"], "BLOCKS", res["blocks"])
    print("V14", [res["v14_no_vwap_fail"].get(q) for q in keys]); print("V15", [res["v15_brain_blocks_where_it_helped"].get(q) for q in keys])
    for yv, (a, b2) in res["per_year_v14_v15"].items():
        print("YEAR_V", yv, [a.get(q) for q in ("trades", "r", "usd")], [b2.get(q) for q in ("trades", "r", "usd")])
    for k in ["all_setups_no_check"] + ["all_setups_" + r for r in RULES]:
        print("ALL", k, [res[k].get(q) for q in keys])
    for name, d in per.items():
        for k, v in d.items():
            print("SETUP", name, k, [v.get(q) for q in keys])
    for yv, d in yrs.items():
        print("YEAR", yv, {k: (v.get("trades"), v.get("r"), v.get("usd")) for k, v in d.items()})
    print("MQH_BEGIN"); print(MQH.read_text()); print("MQH_END")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
