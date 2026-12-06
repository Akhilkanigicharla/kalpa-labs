"""A429: ML brain v2. Model ensemble, ML session brain, top-graded lower-timeframe signals, a regime model for losing
weeks, volatility management; every money row with the EA's 2% open-risk cap.

Rules: research/validation/ml-brain-v2-2026-12-06.md section 0 (committed before results, ef2a147).
Needs the A426 feature cache: python3 research/ml_meta.py features /tmp/gold_m1_stitched_srv.parquet
Usage (from 07-trading): python3 research/ml_brain_v2.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import ml_meta as M  # noqa: E402

OUT = HERE.parent / "reports" / "ml-brain-v2-2026-12-06.json"
LOWER = ["Donchian H1 (H4 trend, Asia/London)", "Donchian M30 (H4 trend, Asia/London)", "X 15min entry, H4 exit", "X 5min entry, H4 exit"]
OPEN_CAP, TOP, VOL_CAP, WEEK = 2.0, 1.5, 1.5, 5
REGIME_FEATS = ["adx_d1", "vol_ratio", "ret_5d", "ret_20d", "sma200_atr", "h4_state", "ltf_last5", "ltf_last20"]


# ---------- models ----------

def numeric(X: pd.DataFrame) -> pd.DataFrame:
    return X.apply(lambda c: c.cat.codes if hasattr(c, "cat") else c).astype(float)


def fit_predict(kind: str, Xtr: pd.DataFrame, ytr, Xte: pd.DataFrame) -> np.ndarray:
    import lightgbm as lgb
    lg = lgb.LGBMClassifier(**M.PARAMS).fit(Xtr, ytr, categorical_feature=[c for c in M.CATS if c in Xtr.columns]).predict_proba(Xte)[:, 1]
    if kind == "lgbm":
        return lg
    import xgboost as xgb
    from sklearn.ensemble import ExtraTreesClassifier
    a, b = numeric(Xtr), numeric(Xte)
    xg = xgb.XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8, random_state=7, n_jobs=2, verbosity=0).fit(a, ytr).predict_proba(b)[:, 1]
    et = ExtraTreesClassifier(n_estimators=400, min_samples_leaf=50, random_state=7, n_jobs=2).fit(a.fillna(-999), ytr).predict_proba(b.fillna(-999))[:, 1]
    return (lg + xg + et) / 3


def walk_forward(X, y, ti, to, kind="lgbm", shuffle_seed=None):
    yr = pd.DatetimeIndex(ti).year.values; p = np.full(len(y), np.nan); base = np.full(len(y), np.nan)
    for Y in range(int(yr.min()) + 1, int(yr.max()) + 1):
        tr = to < np.datetime64(f"{Y}-01-01"); te = yr == Y
        if tr.sum() < M.MIN_TRAIN or not te.any():
            continue
        yt = y[tr] if shuffle_seed is None else M.shuffle_within(y[tr], X.member.values[tr], yr[tr], shuffle_seed + Y)
        p[te] = fit_predict(kind, X[tr], yt, X[te])
        br = pd.Series(yt).groupby(np.asarray(X.member.values[tr])).mean(); base[te] = pd.Series(np.asarray(X.member.values[te])).map(br).fillna(float(np.mean(yt))).values
    return p, base


def within(y, p, member) -> float:
    ok = ~np.isnan(p); a, n = [], []
    for k in np.unique(member[ok]):
        ix = ok & (member == k)
        if len(set(y[ix])) == 2:
            a.append(M.auc(y[ix], p[ix])); n.append(ix.sum())
    return round(float(np.average(a, weights=n)), 4)


# ---------- regime model (one row per server day) ----------

def regime(m: pd.DataFrame, t: pd.DataFrame) -> pd.Series:
    """Walk-forward probability, per server day, that the lower-timeframe trades entered in the next 5 trading days sum below 0 R."""
    import lightgbm as lgb
    days = pd.DatetimeIndex(sorted(set(pd.DatetimeIndex(m.index).normalize()))); days = days[days.weekday < 5]
    probe = pd.DataFrame(dict(strategy="12h buy", t_in=days + pd.Timedelta(minutes=5), t_out=days + pd.Timedelta(minutes=6), side="buy", entry=1.0, stop=0.0, r=0.0))
    f = M.features(m, probe, M.news_server())
    lt = t[t.strategy.isin(LOWER)]; sec = lambda x: x.astype("datetime64[s]").astype(np.int64)
    for k in (5, 20):
        f[f"ltf_last{k}"] = past_book(sec(probe.t_in.values), sec(lt.t_out.values), (lt.r * lt.w).values, k)
    wr = (lt.r * lt.w).groupby(lt.t_in.dt.normalize()).sum().reindex(days, fill_value=0.0).values
    fwd = np.array([wr[i:i + WEEK].sum() if i + WEEK <= len(wr) else np.nan for i in range(len(wr))])
    y = (fwd < 0).astype(float); y[np.isnan(fwd)] = np.nan
    end = days.values[np.minimum(np.arange(len(days)) + WEEK - 1, len(days) - 1)]
    X = f[REGIME_FEATS]; prob = np.full(len(days), np.nan); avg = np.full(len(days), np.nan); yr = days.year.values
    for Y in range(int(yr.min()) + 1, int(yr.max()) + 1):
        tr = (end < np.datetime64(f"{Y}-01-01")) & ~np.isnan(y); te = yr == Y
        if tr.sum() < 500 or not te.any():
            continue
        mdl = lgb.LGBMClassifier(**M.PARAMS).fit(X[tr], y[tr].astype(int)); prob[te] = mdl.predict_proba(X[te])[:, 1]; avg[te] = y[tr].mean()
    return pd.DataFrame(dict(prob=prob, avg=avg, y=y), index=days)


def past_book(t_probe, t_out, r, k) -> np.ndarray:
    o = np.argsort(t_out, kind="stable"); to = t_out[o]; cs = np.r_[0.0, np.cumsum(r[o])]
    n = np.searchsorted(to, t_probe, side="left"); lo = np.maximum(n - k, 0)
    return np.where(n > 0, (cs[n] - cs[lo]) / np.maximum(n - lo, 1), 0.0)


# ---------- volatility management ----------

def vol_mult(m: pd.DataFrame, t_in) -> np.ndarray:
    """min(1.5, median 20-day vol of the past 3 years / current 20-day vol), M5 returns known before entry."""
    c5 = m.close.resample("5min").last().dropna(); v20 = np.log(c5).diff().rolling(5760).std()
    d = v20.resample("1D").last().dropna(); med = d.rolling(756, min_periods=252).median().shift(1)
    known = (c5.index + pd.Timedelta("5min")).values; k = np.searchsorted(known, t_in, side="right") - 1; cur = v20.values[np.maximum(k, 0)]
    md = med.reindex(pd.DatetimeIndex(t_in).normalize()).values
    return np.where(np.isfinite(md) & np.isfinite(cur) & (cur > 0), np.minimum(VOL_CAP, md / cur), 1.0)


# ---------- money with the open-risk cap ----------

def funded(t, first, size, risk) -> dict:
    import e8_account as E
    import e8_funded as F
    ar = F.arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), first, F.LAST)]
    rows = pd.DataFrame([F.simulate(*ar[:4], s0, size, risk, ar[4], False, 0.04, open_cap_pct=OPEN_CAP) for s0 in st]); return F.tally(rows, size)


def money(t, first) -> dict:
    import brain_v7 as B7
    return dict(B7.wsummary(t), f100k_050=funded(t, first, 100_000.0, 0.50), f10k_030=funded(t, first, 10_000.0, 0.30))


def main(path):
    import live_gates as L
    t = pd.read_csv(M.ALL, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True); F_ = pd.read_parquet(M.FEAT); assert len(F_) == len(t)
    X = F_[M.FEATS_A].copy()
    for c in M.CATS:
        X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; mem = t.strategy.values; res = dict(models={})
    cache = Path("/tmp/ml_brain_v2_preds.npz")
    if cache.exists():                                                          # same fixed models and data: reuse a finished run
        z = np.load(cache, allow_pickle=True); P = {k: (z[k + "_p"], z[k + "_b"]) for k in ("lgbm", "ensemble")}; res["models"] = z["models"].item(); res["controls"] = list(z["controls"])
        best = max(P, key=lambda k: res["models"][k])
    else:
        P = {}
        for kind in ("lgbm", "ensemble"):
            P[kind] = walk_forward(X, y, ti, to, kind); res["models"][kind] = within(y, P[kind][0], mem); print(kind, res["models"][kind], flush=True)
        best = max(P, key=lambda k: res["models"][k])
        res["controls"] = [within(y, walk_forward(X, y, ti, to, best, 1000 * s)[0], mem) for s in range(1, 6)]; print("controls", res["controls"], flush=True)
        np.savez(cache, models=res["models"], controls=res["controls"], **{f"{k}_{x}": v for k, (pp, bb) in P.items() for x, v in (("p", pp), ("b", bb))})
    res["model"] = best; p, b = P[best]
    m = L.load(path); first_year = int(pd.DatetimeIndex(ti[~np.isnan(p)]).year.min()); first = f"{first_year}-01-01"; res["first_test_year"] = first_year
    ok = ~np.isnan(p); tt = t[ok].copy(); pp, bb = p[ok], b[ok]; low = tt.strategy.isin(LOWER).values
    keep_h4 = (tt.strategy != "Donchian H4").values | (pp >= bb); sess = tt.strategy.isin(M.SESSION).values
    T1 = tt[sess & keep_h4].assign(w=1.0)
    t2 = (sess & keep_h4) | (low & (pp >= TOP * bb)); T2 = tt[t2].copy(); T2.loc[T2.strategy.isin(M.SESSION), "w"] = 1.0
    rg = regime(m, t); res["regime_auc"] = round(M.auc(rg.y[rg.prob.notna() & rg.y.notna()], rg.prob[rg.prob.notna() & rg.y.notna()]), 4)
    day = T2.t_in.dt.normalize(); r2 = rg.reindex(day.values); calm = (r2.prob.values < r2.avg.values)
    T3 = T2[~T2.strategy.isin(LOWER).values | calm].copy()
    T4 = T2.copy(); vm = vol_mult(m, T4.t_in.values); T4.loc[T4.strategy.isin(LOWER).values, "w"] *= vm[T4.strategy.isin(LOWER).values]
    base = tt[sess].assign(w=1.0); res["session brain"] = money(base, first); res["all-timeframes brain"] = money(tt, first); print("session", res["session brain"]["f100k_050"]["mean_paid"], flush=True)
    res["trials"] = {}
    for k, u in (("T1 ML session brain", T1), ("T2 + top-graded lower timeframes", T2), ("T3 + regime model", T3), ("T4 + volatility management", T4)):
        mo = money(u.reset_index(drop=True), first); s = res["session brain"]
        mn = mo["f100k_050"]["mean_paid"] > s["f100k_050"]["mean_paid"] and mo["f100k_050"]["lost_share"] <= 0.10; sf = mo["f10k_030"]["lost"] <= s["f10k_030"]["lost"]
        sk = res["models"][best] > max(res["controls"])
        res["trials"][k] = dict(money=mo, skill_ok=bool(sk), money_ok=bool(mn), safety_ok=bool(sf), passed=bool(sk and mn and sf)); print(k, mo["f100k_050"]["mean_paid"], mo["f100k_050"]["lost"], res["trials"][k]["passed"], flush=True)
        u.assign(r=u.r.round(3)).to_csv(HERE / "validation" / f"ml-brain-v2-{k.split()[0]}-trades.csv", index=False)
    win = [k for k, v in res["trials"].items() if v["passed"]]; res["pick"] = max(win, key=lambda k: res["trials"][k]["money"]["f100k_050"]["mean_paid"]) if win else None
    OUT.write_text(json.dumps(res, indent=1, default=float)); print("pick", res["pick"]); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
