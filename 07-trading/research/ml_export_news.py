"""A471: train the A429 ensemble with the 3 news-tone inputs (26 inputs) on all all-timeframes trades and export it as
MLN_* arrays (Execution/CMlNews_model.mqh). Trades before the tone history have empty news inputs. Same export and
walker as ml_export.py (A443); the 23-input model file is not touched.

Usage (from 07-trading): python3 research/ml_export_news.py /tmp/gold_m1_stitched_srv.parquet /tmp/gold_news_tone.csv
Research only, not investment advice."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import ml_brain_v2 as V2  # noqa: E402
import ml_export as E  # noqa: E402
import ml_meta as M  # noqa: E402
import news_tone_gate as G  # noqa: E402

MQH = E.MQH.with_name("CMlNews_model.mqh")
SAMPLE = HERE.parent / "tests" / "fixtures" / "ml_news_sample.json"


def main(m1, tone_csv):
    import lightgbm as lgb
    import xgboost as xgb
    from sklearn.ensemble import ExtraTreesClassifier
    import live_gates as L
    t = pd.read_csv(M.ALL, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True)
    F = M.features(L.load(m1), t, M.news_server())
    X = pd.concat([F[M.FEATS_A].copy(), G.tone_inputs(G.load_tone(tone_csv), G.utc_day(t.t_in.values), F.side.values)], axis=1)
    for c in M.CATS:
        X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int)
    lg = lgb.LGBMClassifier(**M.PARAMS).fit(X, y, categorical_feature=M.CATS)
    a = V2.numeric(X)
    xg = xgb.XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8, random_state=7, n_jobs=2, verbosity=0).fit(a, y)
    et = ExtraTreesClassifier(n_estimators=400, min_samples_leaf=50, random_state=7, n_jobs=2).fit(a.fillna(-999), y)
    p = (lg.predict_proba(X)[:, 1] + xg.predict_proba(a)[:, 1] + et.predict_proba(a.fillna(-999))[:, 1]) / 3
    cfg = json.loads(xg.get_booster().save_config()); bs = float(cfg["learner"]["learner_model_param"]["base_score"].strip("[]"))
    margin = math.log(bs / (1 - bs))
    model = (E.nodes_lgb(lg), E.nodes_xgb(xg, list(a.columns)), E.nodes_et(et))
    has = np.flatnonzero(a.news_tone_1d.notna().values); rng = np.random.default_rng(1)
    rows = np.r_[rng.choice(has, size=min(1000, len(has)), replace=False), rng.choice(len(a), size=500, replace=False)]
    worst = max(abs(E.prob(model, list(a.iloc[i].values.astype(float)), margin) - p[i]) for i in rows)
    size = E.write_mqh(model, {}, margin, MQH, prefix="MLN")
    SAMPLE.parent.mkdir(exist_ok=True)                                 # 25 rows with news inputs, for the test that reads the .mqh back
    SAMPLE.write_text(json.dumps([dict(x=[None if math.isnan(v) else float(v) for v in a.iloc[i].values.astype(float)], p=float(p[i])) for i in has[::max(1, len(has) // 25)][:25]]))
    res = dict(inputs=list(a.columns), rows=int(len(a)), rows_with_news=int(len(has)), nodes=[len(x[0]) for x in model], trees=[len(x[1]) for x in model],
               xgb_margin=margin, max_abs_diff=float(worst), mqh_bytes=size,
               news_gain_share=round(float(lg.booster_.feature_importance("gain")[-3:].sum() / lg.booster_.feature_importance("gain").sum()), 4))
    print(res); (HERE.parent / "reports" / "ml-export-news-2026-12-10.json").write_text(json.dumps(res, indent=1)); return 0 if worst < 1e-6 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
