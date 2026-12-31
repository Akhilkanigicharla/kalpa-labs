"""A564: meta-labeling of v2.0's own trades, the quant way (23 Dec 2026, Akhil: "work on them ... today I need it").
Rules fixed before the run: research/quant-ml-2026-12-23.md, trials T0119-T0128.

  Signals  v2.0's trades (v1.9 + desk rule), 2010-2026, exactly as research/final_round.py builds them.
  Label    the trade's own triple-barrier outcome (stop, target or time exit): 1 when its R after stress costs is > 0.
  Inputs   the brain's 16 + top-down 4H/1H/15M/5M (structure, liquidity sweeps, FVG) + order-flow proxies (delta, share of
           rising minutes, session TWAP, yesterday's point of control), H1 FVGs, EMA 9/21/50 on 4 timeframes, volatility
           regime (ATR rank, HMM), sessions, macro (dollar, real and nominal yields, VIX), CFTC managed money, calendar.
  Testing  quarterly walk-forward 2017-2026, trained only on trades closed 5 days before each quarter (purged + embargo);
           the last 20% of each training window is held back to set the thresholds.
  Models   logistic regression (simple baseline), LightGBM, CatBoost (when installed), their average.
  Policies filter (skip the bottom 20%), capped Kelly size (0 to 1.5x), volatility target (0.5x to 1.5x, no ML), Kelly x vol.
  Pass     more profit than v2.0 at the broker's measured costs + $0.20 slippage AND at double costs, worst drop no bigger,
           better in at least 2 of 3 time blocks, last 12 months not worse, deflated Sharpe probability > 0.95.
Usage (from 07-trading): python3 research/quant_ml_run.py /tmp/oanda_m1.parquet OUT_DIR [macro.csv] [COT.csv]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as SS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import brain_findings as BF  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_brain_v2 as QB  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import quant_ml_mistakes as QM  # noqa: E402
import quant_ml_parts as P  # noqa: E402
import stack_hours_v17 as S  # noqa: E402
import topdown_features as TDF  # noqa: E402
from final_parts import money, monte_carlo, stats  # noqa: E402
from of_features import of_features  # noqa: E402

REAL = dict(extra=0.15, swap_long=12.60, swap_short=4.60)          # demo broker's logged figures + $0.20 slippage
NOT_X = set(MB.COLS) | {"y", "r_stress", "usd", "lot", "skip", "mult"}
MISTAKE_RULES: dict = {}
N_TRIALS = 136                                                       # every trial in research/trials.csv up to this run


def build_v20(m):
    gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = BF.features(m, v18); oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST)
    keep = np.where(oos, QF.q1_wild(t), True) & (t.t_in.values >= np.datetime64("2010-01-01"))
    base = t[keep].sort_values("t_in", kind="mergesort").reset_index(drop=True)
    p = QB.forecast_prob(m, base); pdir = np.where(base.side.values > 0, p, 1 - p); boos = base.t_in.values >= np.datetime64(MB.FIRST_TEST)
    mu = np.where(boos & ~np.isnan(pdir) & (pdir < 0.40), 0.0, np.where(boos & ~np.isnan(pdir) & (pdir < 0.45), 0.5, 1.0))
    v = base[mu > 0].assign(w=(base.w * mu)[mu > 0], pdir=pdir[mu > 0]).reset_index(drop=True)
    return v


def events(m):
    from winner_anatomy import utc_to_srv
    e = pd.read_csv(S.events_file(m)); col = next(c for c in e.columns if "utc" in c.lower() or "time" in c.lower() or "date" in c.lower())
    ts = pd.DatetimeIndex(pd.to_datetime(e[col], utc=True, errors="coerce").dropna()).tz_convert(None)
    return pd.DatetimeIndex(utc_to_srv(ts))


def inputs(m, v, macro_csv, cot_csv):
    t = TDF.topdown_features(m, v); t = of_features(m, t); t = P.mtf_ema(m, t); t = P.regime(m, t); t = P.session(t)
    t = P.macro(t, macro_csv)
    try:
        import whale_positioning as WP
        cf = WP.cot_frame(cot_csv) if cot_csv else None
    except Exception as x:  # noqa: BLE001
        print("COT not used:", x, flush=True); cf = None
    t = P.cot(t, cf); t = P.calendar(t, events(m)); t = P.levels(m, t); t = QM.memory(t)
    X = [c for c in t.columns if c not in NOT_X and pd.api.types.is_numeric_dtype(t[c])]
    return t, X


def models():
    import lightgbm as lgb
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    out = {"logit": lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.05, max_iter=2000)),
           "lgbm": lambda: lgb.LGBMClassifier(n_estimators=250, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8,
                                              subsample_freq=1, colsample_bytree=0.6, reg_lambda=5.0, random_state=0, deterministic=True,
                                              force_row_wise=True, verbose=-1)}
    try:
        from catboost import CatBoostClassifier
        out["catboost"] = lambda: CatBoostClassifier(iterations=400, depth=4, learning_rate=0.03, l2_leaf_reg=8, random_seed=0, verbose=False)
    except ImportError:
        print("catboost not installed: skipped", flush=True)
    try:
        from xgboost import XGBClassifier
        out["xgb"] = lambda: XGBClassifier(n_estimators=250, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.6, reg_lambda=5.0, eval_metric="logloss", random_state=0, n_jobs=1)
    except ImportError:
        print("xgboost not installed: skipped", flush=True)
    return out


def walk_forward(t, X):
    """Out-of-sample P(win) per model, the size multipliers of each policy, and LightGBM importance per fold."""
    y = t.y.values.astype(int); A = t[X].values.astype(float); r = t.r_stress.values; atr = t.atr_d1_pct.values
    mk = models(); p = {k: np.full(len(t), np.nan) for k in mk}; p["lgbm_top45"] = np.full(len(t), np.nan); p["lgbm_decay"] = np.full(len(t), np.nan); mult = {}; imp = []
    th = {k: np.full((len(t), 7), np.nan) for k in p}                  # q10, q15, q20, q50, q75, b, f_ref per test trade
    vref = np.full(len(t), np.nan); ts_ns = t.t_in.values.astype("datetime64[s]").astype(float)
    for qs, tr, te in P.folds(t.t_in.values, t.t_out.values):
        cut = int(len(tr) * 0.8); fit, cal = tr[:cut], tr[cut:]
        win, loss = r[tr][r[tr] > 0], -r[tr][r[tr] <= 0]; b = win.mean() / loss.mean() if len(win) and len(loss) else 1.0
        vref[te] = np.nanmedian(atr[tr])
        age_y = np.maximum(0.0, (ts_ns[fit].max() - ts_ns[fit]) / (365.25 * 86400.0))
        w_dec = np.exp(-np.log(2.0) * age_y / 4.0)
        for k, f in mk.items():
            md = f(); md.fit(A[fit], y[fit]); pc = md.predict_proba(A[cal])[:, 1]; p[k][te] = md.predict_proba(A[te])[:, 1]
            fr = np.median(pc - (1 - pc) / b); th[k][te] = [np.quantile(pc, 0.10), np.quantile(pc, 0.15), np.quantile(pc, 0.20), np.quantile(pc, 0.50), np.quantile(pc, 0.75), b, fr]
            if k == "lgbm":
                g = pd.Series(md.booster_.feature_importance("gain"), index=X); imp.append(g / g.sum())
                top_idx = np.argsort(md.booster_.feature_importance("gain"))[-min(45, len(X)):]
                m2 = f(); m2.fit(A[fit][:, top_idx], y[fit]); pc2 = m2.predict_proba(A[cal][:, top_idx])[:, 1]; p["lgbm_top45"][te] = m2.predict_proba(A[te][:, top_idx])[:, 1]
                th["lgbm_top45"][te] = [np.quantile(pc2, 0.10), np.quantile(pc2, 0.15), np.quantile(pc2, 0.20), np.quantile(pc2, 0.50), np.quantile(pc2, 0.75), b, np.median(pc2 - (1 - pc2) / b)]
                m3 = f(); m3.fit(A[fit], y[fit], sample_weight=w_dec); pc3 = m3.predict_proba(A[cal])[:, 1]; p["lgbm_decay"][te] = m3.predict_proba(A[te])[:, 1]
                th["lgbm_decay"][te] = [np.quantile(pc3, 0.10), np.quantile(pc3, 0.15), np.quantile(pc3, 0.20), np.quantile(pc3, 0.50), np.quantile(pc3, 0.75), b, np.median(pc3 - (1 - pc3) / b)]
        print("FOLD", qs.date(), len(fit), len(te), flush=True)
    er, erq = expected_r(t, X)
    p["ensemble"] = np.nanmean(np.vstack([p[k] for k in mk]), axis=0)
    th["ensemble"] = np.nanmean(np.stack([th[k] for k in mk]), axis=0)
    vm = P.vol_mult(atr, vref)
    for k in p:
        ok = ~np.isnan(p[k]); q10, q15, q20, q50, q75, b, fr = th[k][:, 0], th[k][:, 1], th[k][:, 2], th[k][:, 3], th[k][:, 4], th[k][:, 5], th[k][:, 6]
        mult[f"{k} filter"] = np.where(ok & (p[k] < q20), 0.0, 1.0)
        if k in ("xgb", "ensemble"):
            mult[f"{k} filter10"] = np.where(ok & (p[k] < q10), 0.0, 1.0)
            mult[f"{k} soft_cap"] = P.tail_size_mult(p[k], q15, q75, lo=0.75, hi=1.15)
            mult[f"{k} soft_cap_tight"] = P.tail_size_mult(p[k], q15, q75, lo=0.75, hi=1.05)
            mult[f"{k} soft_cap_mid"] = P.tail_size_mult(p[k], q15, q75, lo=0.50, hi=1.12)
            mult[f"{k} soft_cap_win"] = P.tail_size_mult(p[k], q15, q75, lo=0.60, hi=1.15)
            mult[f"{k} filter_boost"] = np.where(~ok, 1.0, np.where(p[k] < q20, 0.0, np.where(p[k] >= q75, 1.15, 1.0)))
            mult[f"{k} filter15_boost"] = np.where(~ok, 1.0, np.where(p[k] < q15, 0.0, np.where(p[k] >= q75, 1.15, 1.0)))
            mult[f"{k} filter15_boost20"] = np.where(~ok, 1.0, np.where(p[k] < q15, 0.0, np.where(p[k] >= q75, 1.20, 1.0)))
            mult[f"{k} filter10_boost"] = np.where(~ok, 1.0, np.where(p[k] < q10, 0.0, np.where(p[k] >= q75, 1.15, 1.0)))
            mult[f"{k} q50"] = np.where(ok & (p[k] < q50), 0.0, 1.0)
            mult[f"{k} q75"] = np.where(ok & (p[k] < q75), 0.0, 1.0)
        if k in ("lgbm", "lgbm_top45", "lgbm_decay", "xgb", "ensemble"):
            tb = P.tail_size_mult(p[k], q15, q75)
            mult[f"{k} tail_boost"] = tb
            mult[f"{k} tail x vol"] = np.clip(tb * vm, 0.5, 1.5)
        km = np.where(ok, P.kelly_mult(np.nan_to_num(p[k], nan=0.5), np.nan_to_num(b, nan=1.0), np.nan_to_num(fr, nan=0.0)), 1.0)
        mult[f"{k} kelly"] = km
        if k in ("lgbm", "ensemble"):
            mult[f"{k} kelly x vol"] = km * vm
    mult["vol target (no ML)"] = vm
    sk, hf, used = QM.mistake_rules_wf(t, P.folds(t.t_in.values, t.t_out.values))
    mult["mistake rules: skip (no ML)"] = sk; mult["mistake rules: half size (no ML)"] = hf; MISTAKE_RULES.update(used)
    for k in er:
        ok = ~np.isnan(er[k]); q20, med = erq[k][:, 0], erq[k][:, 1]
        mult[f"{k} filter"] = np.where(ok & (er[k] < q20), 0.0, 1.0)
        mult[f"{k} size"] = np.where(ok, np.where(er[k] > 0, np.clip(er[k] / np.where(med > 0, med, np.nan), 0.0, 1.5), 0.0), 1.0)
        mult[f"{k} size"] = np.nan_to_num(mult[f"{k} size"], nan=1.0)
    return p, mult, imp


def expected_r(t, X):
    """Wave 2: learn the trade's R itself (a 3-to-1 winner is worth three 1R losers), not just win or lose.
    lgbm_er: LightGBM regression on R after stress costs (squared error, so it learns the MEAN R; run 2 used Huber,
    which learns something near the median R of -1 for a 25% win rate, and skipped nearly everything; winners clipped at 8R);
    lgbm_wt: LightGBM win/lose classifier weighted by |R|, turned into an expected R with the training payoff."""
    import lightgbm as lgb
    y = np.clip(t.r_stress.values, -1.5, 8.0); A = t[X].values.astype(float); out = {k: np.full(len(t), np.nan) for k in ("lgbm_er", "lgbm_wt")}
    q = {k: np.full((len(t), 2), np.nan) for k in out}
    kw = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=120, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_lambda=5.0, random_state=0, deterministic=True, force_row_wise=True, verbose=-1)
    for qs, tr, te in P.folds(t.t_in.values, t.t_out.values):
        cut = int(len(tr) * 0.8); fit, cal = tr[:cut], tr[cut:]
        rg = lgb.LGBMRegressor(objective="regression", **kw).fit(A[fit], y[fit])
        pc = rg.predict(A[cal]); out["lgbm_er"][te] = rg.predict(A[te]); q["lgbm_er"][te] = [np.quantile(pc, 0.2), np.median(pc)]
        yb = (y[fit] > 0).astype(int); cl = lgb.LGBMClassifier(**kw).fit(A[fit], yb, sample_weight=np.abs(y[fit]) + 0.05)
        aw = y[fit][y[fit] > 0].mean(); al = -y[fit][y[fit] <= 0].mean()
        f = lambda Z: cl.predict_proba(Z)[:, 1] * aw - (1 - cl.predict_proba(Z)[:, 1]) * al  # noqa: E731
        pc = f(A[cal]); out["lgbm_wt"][te] = f(A[te]); q["lgbm_wt"][te] = [np.quantile(pc, 0.2), np.median(pc)]
    return out, q


def run_money(t, mult=None):
    sel = t if mult is None else t[mult > 0].assign(w=(t.w * mult)[mult > 0])
    a = LA.account_fixed(sel[MB.COLS].sort_values("t_in").reset_index(drop=True)); return a[(a.skip == "") & (a.t_in >= "2017-01-01")].copy()


def dsr(daily, n, var_sr):
    x = daily.values; sr = x.mean() / x.std(); T = len(x); g3, g4 = SS.skew(x), SS.kurtosis(x, fisher=False); em = 0.5772156649
    sr0 = np.sqrt(var_sr) * ((1 - em) * SS.norm.ppf(1 - 1 / n) + em * SS.norm.ppf(1 - 1 / (n * np.e)))
    return round(float(SS.norm.cdf((sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))), 3)


def report(nm, d, res, ref=None):
    u = money(d, **REAL); r = dict(real=stats(d, u), double=stats(d, money(d)))
    last = d.t_in >= d.t_in.max() - pd.Timedelta(days=365); r["last12_real"] = stats(d[last], u[last])
    r["blocks_real"] = {b: round(float(u[(d.t_in >= x) & (d.t_in < z)].sum()), 0) for b, x, z in P.BLOCKS}
    r["mc_real"] = monte_carlo(d, u); r["avg_size"] = round(float(d.lot.mean()), 3)
    res["bots"][nm] = r; print("BOT", nm, json.dumps(r, default=str), flush=True)
    return u.groupby(d.t_out.dt.normalize()).sum()


def main(path, out_dir, macro_csv=None, cot_csv=None):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True); m = L.load(path)
    v = build_v20(m); t, X = inputs(m, v, macro_csv, cot_csv); print("TRADES", len(t), "INPUTS", len(X), flush=True)
    p, mult, imp = walk_forward(t, X); oos = t.t_in.values >= np.datetime64("2017-01-01")
    res = {"inputs": X, "n_trades": int(len(t)), "bots": {}, "auc_oos": {}}
    from sklearn.metrics import roc_auc_score
    for k, pk in p.items():
        ok = oos & ~np.isnan(pk); res["auc_oos"][k] = round(float(roc_auc_score(t.y.values[ok], pk[ok])), 3)
    days = {"v2.0": report("v2.0", run_money(t), res)}
    for nm, mu in mult.items():
        days[nm] = report(nm, run_money(t, mu), res)
    bd = pd.bdate_range("2017-01-01", t.t_out.max().normalize()); M = pd.DataFrame({k: s.reindex(bd, fill_value=0.0) for k, s in days.items()})
    var_sr = float((M.mean() / M.std()).var()); ref = res["bots"]["v2.0"]
    for nm in mult:
        b = res["bots"][nm]; better = sum(b["blocks_real"][k] > ref["blocks_real"][k] for k in b["blocks_real"])
        b["dsr"] = dsr(M[nm] / 10000.0, N_TRIALS, var_sr)
        b["pass"] = bool(b["real"]["profit"] > ref["real"]["profit"] and b["double"]["profit"] > ref["double"]["profit"]
                         and b["real"]["max_dd"] <= ref["real"]["max_dd"] and better >= 2
                         and b["last12_real"]["profit"] >= ref["last12_real"]["profit"] and b["dsr"] > 0.95)
        b["blocks_better"] = int(better)
    res["dsr_v2.0"] = dsr(M["v2.0"] / 10000.0, N_TRIALS, var_sr)
    if imp:
        I = pd.concat(imp, axis=1); res["importance_top20"] = I.mean(axis=1).sort_values(ascending=False).head(20).round(4).to_dict()
        rk = I.rank(); res["importance_stability_spearman"] = round(float(np.nanmean([rk.iloc[:, i].corr(rk.iloc[:, i + 1], method="spearman")
                                                                                       for i in range(rk.shape[1] - 1)])), 3)
    mk = QM.mistakes(t)
    res["mistakes"] = mk.to_dict("records"); res["mistake_rules_by_quarter"] = MISTAKE_RULES; (out / "mistakes-journal.md").write_text(QM.journal(mk, str(pd.Timestamp.now(tz="UTC").date())))
    (out / "quant-ml-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    print("PASSED", [k for k, b in res["bots"].items() if b.get("pass")], flush=True)
    return 0


if __name__ == "__main__":
    a = sys.argv
    sys.exit(main(a[1], a[2], a[3] if len(a) > 3 else None, a[4] if len(a) > 4 else None))
