"""A443: train the A429 ensemble once on all all-timeframes trades and export every tree as plain arrays for the EA
(Execution/CMlGate.mqh), plus a Python walker used to prove the export equals predict_proba.

Usage (from 07-trading): python3 research/ml_export.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import ml_brain_v2 as V2  # noqa: E402
import ml_meta as M  # noqa: E402

MQH = HERE.parent / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMlGate_model.mqh"
CACHE = Path("/tmp/ml_export_train.parquet")
# node modes: 0 = x <= thr (LightGBM numeric, ExtraTrees), 1 = x < thr (XGBoost), 2 = category in bitmask (LightGBM)


def train(m1: str):
    import lightgbm as lgb
    import xgboost as xgb
    from sklearn.ensemble import ExtraTreesClassifier
    import live_gates as L
    t = pd.read_csv(M.ALL, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True)
    X = M.features(L.load(m1), t, M.news_server())[M.FEATS_A].copy()
    for c in M.CATS:
        X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int)
    lg = lgb.LGBMClassifier(**M.PARAMS).fit(X, y, categorical_feature=M.CATS)
    a = V2.numeric(X)
    xg = xgb.XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8, random_state=7, n_jobs=2, verbosity=0).fit(a, y)
    et = ExtraTreesClassifier(n_estimators=400, min_samples_leaf=50, random_state=7, n_jobs=2).fit(a.fillna(-999), y)
    base = {int(k): float(v) for k, v in pd.Series(y).groupby(a.member.values).mean().items()}
    p = (lg.predict_proba(X)[:, 1] + xg.predict_proba(a)[:, 1] + et.predict_proba(a.fillna(-999))[:, 1]) / 3
    return lg, xg, et, base, a, p


def nodes_lgb(lg):
    out, roots = [], []
    for tr in lg.booster_.dump_model()["tree_info"]:
        roots.append(len(out)); stack = [(tr["tree_structure"], None, None)]
        def add(n):
            i = len(out); out.append(None)
            if "leaf_value" in n:
                out[i] = dict(f=-1, t=0.0, l=-1, r=-1, v=float(n["leaf_value"]), mode=0, dl=0, cat=0, nz=0)
                return i
            mt = n.get("missing_type", "None"); cat = 0; mode = 0; thr = 0.0
            if n["decision_type"] == "==":
                mode = 2
                for k in str(n["threshold"]).split("||"):
                    cat |= 1 << int(k)
            else:
                thr = float(n["threshold"])
            rec = dict(f=int(n["split_feature"]), t=thr, l=0, r=0, v=0.0, mode=mode, dl=int(bool(n["default_left"])), cat=cat,
                       nz={"None": 1, "Zero": 2, "NaN": 0}[mt])
            out[i] = rec; rec["l"] = add(n["left_child"]); rec["r"] = add(n["right_child"])
            return i
        add(tr["tree_structure"])
    return out, roots


def nodes_xgb(xg, names):
    out, roots = [], []
    fi = {n: k for k, n in enumerate(names)}
    for js in xg.get_booster().get_dump(dump_format="json"):
        tr = json.loads(js); roots.append(len(out))
        def add(n):
            i = len(out); out.append(None)
            if "leaf" in n:
                out[i] = dict(f=-1, t=0.0, l=-1, r=-1, v=float(n["leaf"]), mode=1, dl=0, cat=0, nz=0)
                return i
            ch = {c["nodeid"]: c for c in n["children"]}
            rec = dict(f=fi[n["split"]], t=float(n["split_condition"]), l=0, r=0, v=0.0, mode=1, dl=int(n["missing"] == n["yes"]), cat=0, nz=0)
            out[i] = rec; rec["l"] = add(ch[n["yes"]]); rec["r"] = add(ch[n["no"]])
            return i
        add(tr)
    return out, roots


def nodes_et(et):
    out, roots = [], []
    for est in et.estimators_:
        tr = est.tree_; off = len(out); roots.append(off)
        for k in range(tr.node_count):
            if tr.children_left[k] == -1:
                v = tr.value[k][0]; out.append(dict(f=-1, t=0.0, l=-1, r=-1, v=float(v[1] / v.sum()), mode=0, dl=0, cat=0, nz=0))
            else:
                out.append(dict(f=int(tr.feature[k]), t=float(tr.threshold[k]), l=off + int(tr.children_left[k]), r=off + int(tr.children_right[k]),
                                v=0.0, mode=0, dl=0, cat=0, nz=0))
    return out, roots


def walk(nodes, root, x):
    """The MQL walker, in Python. nz: 0 = NaN goes default side, 1 = LightGBM 'None' (NaN -> 0), 2 = 'Zero' (0 or NaN -> default)."""
    i = root
    while nodes[i]["l"] != -1:
        n = nodes[i]; v = x[n["f"]]
        if n["mode"] == 2:
            go_left = (not math.isnan(v)) and v >= 0 and ((n["cat"] >> int(v)) & 1) == 1
        elif n["mode"] == 1:
            go_left = bool(n["dl"]) if math.isnan(v) else bool(np.float32(v) < np.float32(n["t"]))   # XGBoost compares in float32
        else:
            if n["nz"] == 1 and math.isnan(v):
                v = 0.0
            if math.isnan(v) or (n["nz"] == 2 and abs(v) <= 1e-35):
                go_left = bool(n["dl"])
            else:
                go_left = v <= n["t"]
        i = n["l"] if go_left else n["r"]
    return nodes[i]["v"]


def prob(model, x, xgb_margin):
    (ln, lr), (xn, xr), (en, er) = model
    s = sum(walk(ln, r, x) for r in lr); pl = 1 / (1 + math.exp(-s))
    s = sum(walk(xn, r, x) for r in xr) + xgb_margin; px = 1 / (1 + math.exp(-s))
    xe = [(-999.0 if math.isnan(v) else v) for v in x]; pe = sum(walk(en, r, xe) for r in er) / len(er)
    return (pl + px + pe) / 3


def write_mqh(model, base, xgb_margin, path=MQH, prefix="MLG"):   # A471: prefix "MLN" = the 26-input news model
    def arr(name, typ, vals, fmt):
        body = ",".join(fmt(v) for v in vals); return f"const {typ} {name}[] = {{{body}}};\n"
    g = lambda d: repr(float(d))
    s = ["//+------------------------------------------------------------------+\n//| A443 generated by research/ml_export.py - do not edit by hand.   |\n//+------------------------------------------------------------------+\n",
         f"#define {prefix}_XGB_MARGIN {repr(float(xgb_margin))}\n"]
    for tag, (nodes, roots) in zip(("LG", "XG", "ET"), model):
        s.append(arr(f"{prefix}_{tag}_F", "int", [n["f"] for n in nodes], str))
        s.append(arr(f"{prefix}_{tag}_T", "double", [n["t"] for n in nodes], g))
        s.append(arr(f"{prefix}_{tag}_L", "int", [n["l"] for n in nodes], str))
        s.append(arr(f"{prefix}_{tag}_R", "int", [n["r"] for n in nodes], str))
        s.append(arr(f"{prefix}_{tag}_V", "double", [n["v"] for n in nodes], g))
        s.append(arr(f"{prefix}_{tag}_M", "int", [n["mode"] * 100 + n["dl"] * 10 + n["nz"] for n in nodes], str))
        s.append(arr(f"{prefix}_{tag}_C", "int", [n["cat"] for n in nodes], str))
        s.append(arr(f"{prefix}_{tag}_ROOT", "int", roots, str))
    if prefix != "MLG":
        path.write_text("".join(s)); return path.stat().st_size
    news = pd.to_datetime(pd.read_csv(M.EVENTS).event_utc, utc=True).sort_values()
    s.append(arr("MLG_NEWS_UTC", "long", [int(x.timestamp()) for x in news], str))   # same list as ml_meta.news_server(), as UTC seconds
    s.append(arr("MLG_BASE", "double", [float(base.get(k, np.nan)) if k in base else -1.0 for k in range(len(M.MEMBERS))], g))
    path.write_text("".join(s)); return path.stat().st_size


def main(m1):
    lg, xg, et, base, a, p = train(m1)
    cfg = json.loads(xg.get_booster().save_config()); bs = float(cfg["learner"]["learner_model_param"]["base_score"].strip("[]"))
    margin = math.log(bs / (1 - bs))
    model = (nodes_lgb(lg), nodes_xgb(xg, list(a.columns)), nodes_et(et))
    rng = np.random.default_rng(1); rows = rng.choice(len(a), size=min(1500, len(a)), replace=False)
    worst = max(abs(prob(model, list(a.iloc[i].values.astype(float)), margin) - p[i]) for i in rows)
    size = write_mqh(model, base, margin)
    a.assign(p=p).to_parquet(CACHE)
    res = dict(nodes=[len(x[0]) for x in model], trees=[len(x[1]) for x in model], base={M.MEMBERS[k]: round(v, 4) for k, v in base.items()},
               xgb_margin=margin, max_abs_diff=float(worst), mqh_bytes=size)
    print(res); (HERE.parent / "reports" / "ml-export-2026-12-09.json").write_text(json.dumps(res, indent=1)); return 0 if worst < 1e-6 else 1   # XGBoost adds its leaves in float32: about 2e-7


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
