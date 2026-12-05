"""A394: the quant brain rebuilt so the EA can run it: 15 inputs from the strategy's own bars and clock,
a small gradient-boosted model, exported as MQL5 arrays.
A395: 8 scalping strategies (M5, M15) added; setups the EA would refuse for a too-near stop are left out.

Rules: research/validation/brain-mt5-2026-12-05.md and brain-scalp-2026-12-05.md, section 0 of each (committed before results).
Usage (from 07-trading): python3 research/brain_mt5.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "brain-scalp-2026-12-05.json"
MQH = HERE.parent / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CBrainModel.mqh"
VEC = HERE / "validation" / "brain-mt5-vectors.json"
SLOW = [("fresh_v", "long", "1h"), ("qm", "long", "1h"), ("qm", "short", "1h"), ("fresh_v", "long", "2h"), ("fresh_v", "short", "2h"), ("qm", "long", "2h"),
           ("fresh_v", "long", "4h"), ("fresh_v", "short", "4h"), ("qm", "long", "4h"), ("qm", "short", "4h"), ("fresh_v", "long", "12h")]
SCALP = [(s, d, tf) for tf in ("5min", "15min") for s in ("fresh_v", "qm") for d in ("long", "short")]      # A395, EA indices 13-20
STREAMS = SLOW + SCALP
MIN_STOP = 1.50                                            # the EA skips a stop nearer than max(inp_MinStopUsd, 3 x spread)
FEATURES = ["tf_min", "setup", "side", "hour", "dow", "stop_atr", "pull", "body", "range", "run10", "pos50", "comp", "ema50", "slope", "stop_pct"]
RR, LABEL_COST, MAX_STOP, PICK, FIRST_YEAR, SPLIT = 1.0, 0.20, 120.0, 0.70, 2013, pd.Timestamp("2019-07-01")
MODEL = dict(max_iter=60, max_leaf_nodes=15, random_state=0)


def inputs(d: pd.DataFrame, zk, top, stop, tf: str, setup: str, side: str) -> np.ndarray:
    """The 15 inputs at each setup's bar k. Written the way the EA computes them (CMixEngine::BrainScoreOf):
    plain loops over closed bars, ATR = mean true range, EMAs seeded with the first close. NaN row if k < 100."""
    o, h, lo, c = d.open.values, d.high.values, d.low.values, d.close.values; n = len(c)
    tr = np.empty(n); tr[0] = h[0] - lo[0]
    tr[1:] = np.maximum(h[1:] - lo[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(lo[1:] - c[:-1])))
    cs = np.r_[0.0, np.cumsum(tr)]
    e9 = np.empty(n); e50 = np.empty(n); e9[0] = e50[0] = c[0]
    for i in range(1, n):
        e9[i] = 0.2 * c[i] + 0.8 * e9[i - 1]
        e50[i] = (2.0 / 51.0) * c[i] + (1.0 - 2.0 / 51.0) * e50[i - 1]
    step = pd.Timedelta(tf); when = d.index[zk] + step                     # the bar's close = when the EA decides
    X = np.full((len(zk), len(FEATURES)), np.nan)
    for j, k in enumerate(zk):
        if k < 100:
            continue
        a = (cs[k + 1] - cs[k - 13]) / 14.0; a100 = (cs[k + 1] - cs[k - 99]) / 100.0
        if a <= 0:
            continue
        lo50 = lo[k - 49:k + 1].min(); hi50 = h[k - 49:k + 1].max(); rng = h[k] - lo[k]
        X[j] = [step.total_seconds() / 60.0, 0.0 if setup == "fresh_v" else 1.0, 1.0 if side == "long" else -1.0,
                float(when[j].hour), float(when[j].dayofweek), (top[j] - stop[j]) / a, (c[k] - top[j]) / a,
                abs(c[k] - o[k]) / rng if rng > 0 else 0.0, rng / a, (c[k] - c[k - 10]) / a,
                (c[k] - lo50) / (hi50 - lo50) if hi50 > lo50 else 0.5, a / a100 if a100 > 0 else 1.0,
                (c[k] - e50[k]) / a, (e9[k] - e9[k - 3]) / a, (top[j] - stop[j]) / top[j]]
    return X


def build(m1s: pd.DataFrame):
    """Every setup of every stream: inputs, stand-alone 1R outcome, decision and end times. Inputs are NaN (never scored,
    never traded) when the stop is nearer than MIN_STOP in real price."""
    import ea_order as EO, scalp14 as S
    import quant_brain as B
    rows = []
    for sid, (setup, side, tf) in enumerate(STREAMS):
        d = EO.oriented(m1s.resample(tf).agg(S.AGG).dropna(), side); zk, top, stop = EO.zones(d, setup); step = pd.Timedelta(tf)
        wait, hold = EO.PARAMS[tf]
        ok, xb, en, xp = B._alone(d.high.values, d.low.values, d.close.values, d.open.values, zk, top, stop, wait, hold, RR)
        safe = np.where(ok, en, 1.0); xs = np.where(ok, xp, 1.0)
        gross, risk = (xs - safe, safe - stop) if side == "long" else (1 / safe - 1 / xs, 1 / stop - 1 / safe)
        p = pd.DataFrame(inputs(d, zk, top, stop, tf, setup, side), columns=FEATURES)
        p.loc[((top - stop) if side == "long" else (1 / stop - 1 / top)) < MIN_STOP, FEATURES] = np.nan
        p["sid"] = sid; p["zi"] = np.arange(len(zk)); p["t"] = d.index[zk] + step; p["end"] = d.index[xb] + step
        p["ok"] = ok; p["r"] = np.where(ok, (gross - LABEL_COST) / risk, np.nan)
        rows.append(p)
    return pd.concat(rows, ignore_index=True)


def fit(X, y):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(**MODEL).fit(X, y)


def walk_forward(pool: pd.DataFrame, shuffle: bool = False, pick: float = PICK) -> np.ndarray:
    """True for every setup from FIRST_YEAR on that the brain of its year lets through."""
    valid = pool[FEATURES].notna().all(axis=1).values; lab = valid & pool.ok.values; y = (pool.r.values > 0).astype(int)
    yr = pool.t.dt.year.values; keep = np.zeros(len(pool), bool); rng = np.random.default_rng(0); V = pool[FEATURES].values
    for Y in range(FIRST_YEAR, int(yr.max()) + 1):
        tr = lab & (pool.end.values < np.datetime64(f"{Y}-01-01")); te = valid & (yr == Y)
        if te.sum() == 0 or tr.sum() < 1000:
            continue
        m = fit(V[tr], rng.permutation(y[tr]) if shuffle else y[tr])
        cut = np.quantile(m.predict_proba(V[tr])[:, 1], pick)
        keep[np.flatnonzero(te)] = m.predict_proba(V[te])[:, 1] >= cut
    return keep


def simulate(m1s, gs, ge, pool: pd.DataFrame, mask: np.ndarray, rr: float = RR) -> pd.DataFrame:
    out = []
    for sid, (setup, side, tf) in enumerate(STREAMS):
        me = pool.sid.values == sid; k = np.zeros(int(me.sum()), bool); k[pool.zi.values[me & mask]] = True
        if k.any():
            out.append(L.run(m1s, gs, ge, setup, side, tf, rr=rr, max_stop=MAX_STOP, spread=L.SPREAD, cost=0.0, keep=k))
    t = pd.concat(out, ignore_index=True)
    return t[t.t_in >= f"{FIRST_YEAR}-01-01"].sort_values("t_in").reset_index(drop=True)


def stats(t: pd.DataFrame, weeks: float) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    two = t[t.t_in >= "2024-12-05"]; y26 = t[t.t_in >= "2026-01-01"]
    return dict(trades=int(len(t)), per_week=round(len(t) / weeks, 1), win=round(float((t.r > 0).mean()), 3), r=f(t.r), total_r=round(float(t.r.sum()), 1),
                r_h1=f(t.r[t.t_in < SPLIT]), r_h2=f(t.r[t.t_in >= SPLIT]), usd=round(float(t.usd_001.sum()), 0),
                last2y=dict(trades=int(len(two)), win=round(float((two.r > 0).mean()), 3), usd=round(float(two.usd_001.sum()), 0)),
                y2026=dict(trades=int(len(y26)), win=round(float((y26.r > 0).mean()), 3), usd=round(float(y26.usd_001.sum()), 0)),
                by_stream={k: [int(n), round(float(u), 0)] for k, n, u in zip(*[t.groupby("stream").usd_001.agg(a).pipe(lambda s: s.index if i == 0 else s.values) for i, a in enumerate(("size", "size", "sum"))])})


def export(model) -> dict:
    """Flatten the trees into parallel arrays. Leaf: feat = -1. Go left when x[feat] <= thr."""
    feat, thr, left, right, val, root = [], [], [], [], [], []
    for (p,) in model._predictors:
        base = len(feat); root.append(base)
        for nd in p.nodes:
            leaf = bool(nd["is_leaf"])
            feat.append(-1 if leaf else int(nd["feature_idx"])); thr.append(0.0 if leaf else float(nd["num_threshold"]))
            left.append(0 if leaf else base + int(nd["left"])); right.append(0 if leaf else base + int(nd["right"])); val.append(float(nd["value"]) if leaf else 0.0)
    return dict(base=float(np.ravel(model._baseline_prediction)[0]), feat=feat, thr=thr, left=left, right=right, val=val, root=root)


def score_ref(a: dict, x) -> float:
    """Plain re-implementation of the model; CBrainModel.mqh::BrainScore is this, line for line."""
    s = a["base"]
    for k in a["root"]:
        while a["feat"][k] >= 0:
            k = a["left"][k] if x[a["feat"][k]] <= a["thr"][k] else a["right"][k]
        s += a["val"][k]
    return 1.0 / (1.0 + np.exp(-s))


def write_mqh(a: dict, cut: float, path=MQH):
    num = lambda v: ", ".join(repr(float(x)) for x in v); ints = lambda v: ", ".join(str(int(x)) for x in v)
    path.write_text(f"""//+------------------------------------------------------------------+
//| CBrainModel.mqh - GENERATED by research/brain_mt5.py (A394, A395). |
//| Do not edit by hand. Quant brain: {len(a['root'])} trees, {len(a['feat'])} nodes, {len(FEATURES)} inputs.      |
//| Inputs, in order: {', '.join(FEATURES[:8])},
//|   {', '.join(FEATURES[8:])}
//| Suggested inp_BrainMin (70th percentile of training scores): {cut:.4f}
//+------------------------------------------------------------------+
#ifndef CBRAINMODEL_MQH
#define CBRAINMODEL_MQH

#define BRAIN_INPUTS {len(FEATURES)}
#define BRAIN_TREES  {len(a['root'])}
const double BRAIN_BASE = {a['base']!r};
const int    BRAIN_ROOT[]  = {{{ints(a['root'])}}};
const int    BRAIN_FEAT[]  = {{{ints(a['feat'])}}};
const double BRAIN_THR[]   = {{{num(a['thr'])}}};
const int    BRAIN_LEFT[]  = {{{ints(a['left'])}}};
const int    BRAIN_RIGHT[] = {{{ints(a['right'])}}};
const double BRAIN_VAL[]   = {{{num(a['val'])}}};

//--- score between 0 and 1: the model's estimate that the setup, traded alone at 1R, ends above zero
double BrainScore(const double &x[])
{{
   double s = BRAIN_BASE;
   for(int t = 0; t < BRAIN_TREES; t++)
   {{
      int k = BRAIN_ROOT[t];
      while(BRAIN_FEAT[k] >= 0)
         k = (x[BRAIN_FEAT[k]] <= BRAIN_THR[k]) ? BRAIN_LEFT[k] : BRAIN_RIGHT[k];
      s += BRAIN_VAL[k];
   }}
   return 1.0 / (1.0 + MathExp(-s));
}}

#endif // CBRAINMODEL_MQH
""")


def read_mqh(path=MQH) -> dict:
    """The arrays back out of the generated file (used by the tests to check what ships)."""
    s = path.read_text(); arr = lambda name, f: [f(x) for x in re.search(name + r"\[\]\s*=\s*\{([^}]*)\}", s).group(1).split(",")]
    return dict(base=float(re.search(r"BRAIN_BASE = ([-0-9.e]+);", s).group(1)), root=arr("BRAIN_ROOT", int), feat=arr("BRAIN_FEAT", int), thr=arr("BRAIN_THR", float),
                left=arr("BRAIN_LEFT", int), right=arr("BRAIN_RIGHT", int), val=arr("BRAIN_VAL", float))


def main(path):
    m1s = L.load(path); gs, ge = L.gates(m1s, extended=True); pool = build(m1s); res = dict(setups=int(len(pool)))
    live = (pool.t.dt.year >= FIRST_YEAR).values & pool[FEATURES].notna().all(axis=1).values
    weeks = (m1s.index[-1] - pd.Timestamp(f"{FIRST_YEAR}-01-01")).days / 7
    for name, mask in (("no brain", live), ("brain", walk_forward(pool)), ("brain trained on shuffled labels", walk_forward(pool, shuffle=True))):
        t = simulate(m1s, gs, ge, pool, mask); fast = t.stream.str.endswith("min").values
        res[name] = dict(stats(t, weeks), scalp=stats(t[fast], weeks), slow=stats(t[~fast], weeks))
        print(name, {k: v for k, v in res[name].items() if k not in ("by_stream", "scalp", "slow")}, flush=True)
    lab = pool[FEATURES].notna().all(axis=1).values & pool.ok.values & (pool.end.values < np.datetime64(m1s.index[-1]))
    V = pool[FEATURES].values; model = fit(V[lab], (pool.r.values[lab] > 0).astype(int)); p = model.predict_proba(V[lab])[:, 1]
    cut = float(np.quantile(p, PICK)); a = export(model); write_mqh(a, cut)
    idx = np.random.default_rng(0).choice(np.flatnonzero(lab), 2000, replace=False)
    ref = np.array([score_ref(a, V[i]) for i in idx]); err = float(np.abs(ref - model.predict_proba(V[idx])[:, 1]).max())
    back = read_mqh(); err2 = float(max(abs(score_ref(back, V[i]) - score_ref(a, V[i])) for i in idx[:300]))
    VEC.write_text(json.dumps(dict(features=FEATURES, cut=round(cut, 4), x=[[float(v) for v in V[i]] for i in idx[:40]], score=[float(s) for s in ref[:40]]), indent=0))
    last = pool[(pool.t >= "2026-11-30") & pool[FEATURES].notna().all(axis=1)].copy(); last["score"] = model.predict_proba(last[FEATURES].values)[:, 1]
    res["deploy"] = dict(trained_on=int(lab.sum()), nodes=len(a["feat"]), trees=len(a["root"]), cut=round(cut, 4), share_above_cut=round(float((p >= cut).mean()), 3),
                         export_max_error=err, mqh_roundtrip_max_error=err2,
                         last_week=[dict(stream=" ".join(STREAMS[int(r.sid)]), decided_server=str(r.t), score=round(float(r.score), 3), take=bool(r.score >= cut)) for r in last.itertuples()])
    print("deploy", {k: v for k, v in res["deploy"].items() if k != "last_week"}, "| last week setups:", len(last), "taken:", int((last.score >= cut).sum()), flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
