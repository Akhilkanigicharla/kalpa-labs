"""A469: selector brain. One walk-forward ML scores every signal of every strategy (own + reels + friend, failed ones
included) and keeps those with predicted R above a line (trials 615-617); money test vs v1.2 on five firms.
Rules: research/validation/selector-brain-2026-12-10.md section 1 (committed before results, a426a97).
Usage (from 07-trading): python3 research/selector_brain.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import final_brain_v11 as F  # noqa: E402
import integrated_brain as I  # noqa: E402
import ml_meta as M  # noqa: E402
import prop_firms as P  # noqa: E402
import volume_profile_money as VM  # noqa: E402

OUT = HERE.parent / "reports" / "selector-brain-2026-12-10.json"
CACHE = Path("/tmp/selector_pool.parquet")
OWN = {"Volume profile breakout": "volume-profile-tpo-trades-2009-2026.csv", "EMT 5m": "exhaustion-mean-trades-2009-2026.csv",
       "OB strong H1": "ob-strength-strong-trades-2009-2026.csv"}
NEW = {"Friend SMC M15": "friend-smc-f1-trades-2009-2026.csv", "VWAP fade": "vwap-wave-twap-trades-2009-2026.csv",
       "VWAP break fail": "vwap-breakout-fail-trades-2009-2026.csv", "IB fade": "initial-balance-madonna-trades-2009-2026.csv",
       "IB breakout": "initial-balance-breakout-trades-2009-2026.csv", "Candle group": "candle-group-trades-2009-2026.csv",
       "3 candle": "three-candle-trades-2009-2026.csv", "Tradefather": "tradefather-trades-2009-2026.csv",
       "Fib OTE": "fib-ote-trades-2009-2026.csv", "Asia EQ": "asia-eq-trades-2009-2026.csv", "Valid FVG": "valid-fvg-trades-2009-2026.csv"}
LO, HI, FIRST = -1.5, 6.0, 2012


def pool() -> pd.DataFrame:
    base = P.brains()["v1.0.1 + Williams"]; cols = list(base.columns)
    a = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    parts = [base.assign(own=True), a[a.strategy.isin(A.LOWER)][cols].assign(own=True)]
    parts += [F.load(n, f)[cols].assign(own=True) for n, f in OWN.items()] + [F.load(n, f)[cols].assign(own=False) for n, f in NEW.items()]
    t = pd.concat(parts).sort_values("t_in").reset_index(drop=True); t["side"] = t.side.astype(str)
    return t


def walk(X, y, t_in, t_out, seed=None):
    """Out-of-sample predicted R per trade (NaN before the first test year or with under 1,000 training trades)."""
    import lightgbm as lgb
    from sklearn.ensemble import ExtraTreesRegressor
    yy = np.clip(y, LO, HI); pred = np.full(len(y), np.nan); yr = pd.DatetimeIndex(t_in).year.values
    Xn = X.copy()
    for c in ("member", "session"):
        Xn[c] = Xn[c].astype(int)
    Xn = Xn.fillna(-999)
    for Y in range(FIRST, int(yr.max()) + 1):
        tr = t_out < np.datetime64(f"{Y}-01-01"); te = yr == Y
        if tr.sum() < 1000 or not te.any():
            continue
        ytr = yy[tr]
        if seed is not None:
            ytr = np.random.default_rng(seed + Y).permutation(ytr)
        lg = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=50, colsample_bytree=0.8, subsample=0.8,
                               subsample_freq=1, random_state=7, verbose=-1, n_jobs=2).fit(X[tr], ytr, categorical_feature=["member", "session"])
        et = ExtraTreesRegressor(n_estimators=400, min_samples_leaf=50, random_state=7, n_jobs=2).fit(Xn[tr], ytr)
        pred[te] = (lg.predict(X[te]) + et.predict(Xn[te])) / 2
    return pred


def skill(y, pred) -> dict:
    ok = ~np.isnan(pred); a, b = y[ok & (pred >= 0)], y[ok & (pred < 0)]
    return dict(n_take=int(len(a)), r_take=round(float(a.mean()), 3) if len(a) else None, n_skip=int(len(b)), r_skip=round(float(b.mean()), 3) if len(b) else None)


def halves(rows):
    mid = rows.start.iloc[len(rows) // 2]; return float(rows[rows.start < mid].paid.mean()), float(rows[rows.start >= mid].paid.mean())


def main(m1):
    import live_gates as L
    if CACHE.exists():
        t = pd.read_parquet(CACHE)
    else:
        t = pool(); X = M.features(L.load(m1), t, M.news_server())[M.FEATS_A]
        names = sorted(t.strategy.unique()); X["member"] = pd.Categorical(t.strategy, categories=names).codes
        for c in M.FEATS_A:
            t["f_" + c] = X[c].values
        t.to_parquet(CACHE)
    X = t[["f_" + c for c in M.FEATS_A]].rename(columns=lambda c: c[2:])
    for c in ("member", "session"):
        X[c] = X[c].astype("category")
    y = t.r.values.astype(float); ti, to = t.t_in.values, t.t_out.values
    t["pred"] = walk(X, y, ti, to); res = dict(candidates=int(len(t)), strategies=int(t.strategy.nunique()), skill=skill(y, t.pred.values))
    res["controls"] = [skill(y, walk(X, y, ti, to, seed=1000 * s)) for s in (1, 2, 3)]
    oos = t[t.pred.notna()]
    res["by_strategy"] = {k: dict(n=int(len(g)), r_all=round(float(g.r.mean()), 3), kept=int((g.pred >= 0).sum()),
                                  r_kept=round(float(g[g.pred >= 0].r.mean()), 3) if (g.pred >= 0).any() else None) for k, g in oos.groupby("strategy")}
    print(res["skill"], res["controls"], flush=True); print(pd.DataFrame(res["by_strategy"]).T.to_string(), flush=True)
    cols = list(P.brains()["v1.0.1 + Williams"].columns); A_LOW0 = list(A.LOWER); A.LOWER = list(set(A_LOW0) | {"EMT 5m", "Friend SMC M15"})
    tt = t[t.t_in >= f"{FIRST}-01-01"]
    V = {"Q1 v1.2 strategies, pred >= 0": tt[tt.own & (tt.pred >= 0)], "Q2 all strategies, pred >= 0": tt[tt.pred >= 0], "Q3 all strategies, pred >= 0.10": tt[tt.pred >= 0.10]}
    V = {k: A.one_at_a_time(v[cols].reset_index(drop=True)) for k, v in V.items()}
    # v1.2 reference, as research/friend_smc_money.py
    base = P.brains()["v1.0.1 + Williams"]; a = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    gated = I.gate(I.attach(pd.concat([base, a[a.strategy.isin(A_LOW0)][cols]]), I.scores()), "lower")
    low = A.one_at_a_time(pd.concat([gated[cols], F.load("EMT 5m", OWN["EMT 5m"])[cols]]).sort_values("t_in").reset_index(drop=True))
    v12 = pd.concat([low[cols], VM.vp_trades()[cols], F.load("OB strong H1", OWN["OB strong H1"])[cols]]).sort_values("t_in").reset_index(drop=True)
    res["trades_a_year"] = {k: round(len(v) / 14.4) for k, v in V.items()}; res["grid"] = []
    for fn, f in P.FIRMS.items():
        r0 = I.run(v12, f); x0 = P.tally(r0); h0 = halves(r0)
        for vn, v in V.items():
            r1 = I.run(v, f); x1 = P.tally(r1); h1 = halves(r1)
            ok = x1["lost"] <= x0["lost"] and x1["mean_paid"] > x0["mean_paid"] and h1[0] >= h0[0] and h1[1] >= h0[1]
            res["grid"].append(dict(firm=fn, variant=vn, v12_paid=x0["mean_paid"], v12_lost=x0["lost"], paid=x1["mean_paid"], lost=x1["lost"], half1=round(h1[0]), half2=round(h1[1]), passed=bool(ok)))
            print(fn, "|", vn, x0["mean_paid"], x0["lost"], "->", x1["mean_paid"], x1["lost"], ok, flush=True)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
