"""A403: quant brain v3: a meta-labelling brain on the two strategies with positive evidence (fresh_v long 12h, Donchian H4).

Rules: research/validation/brain-v3-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_v3.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import e8_account as E  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "brain-v3-2026-12-05.json"
LIST12 = HERE / "validation" / "broker-data-trades-12h-2004-2026.csv"
CSV = HERE / "validation" / "brain-v3-trades-2009-2026.csv"
NEIGHBOURS = ((15, 8), (30, 15))
FEATURES = ["strategy", "side", "hour", "dow", "stop_atr", "trend20", "trend120", "vol", "pos50", "ema50", "day_trend", "prev_r", "loss5"]
MODEL = dict(max_iter=40, max_leaf_nodes=4, min_samples_leaf=40, random_state=0)
SKIP, MIN_TRAIN, EDGE = 0.30, 300, 0.03
RISKS, FIRST, LAST, NO_LIMIT, IDLE = (0.50, 1.00), "2010-01-01", "2025-06-30", 36500, 60


def universe(m, closed) -> pd.DataFrame:
    """Both strategies' trades from the first bar of the 1-minute data, in entry order."""
    a = pd.read_csv(LIST12, parse_dates=["opened_server", "closed_server"]); a = a[(a.setting == "2.0R") & (a.opened_server >= m.index[0])]
    t12 = pd.DataFrame(dict(strategy=0, t_in=a.opened_server.values, t_out=a.closed_server.values, side=1, entry=a.entry.values, stop=a.stop.values, usd_001=a.usd_per_001_lot.values, r=a.r.values))
    d = N.trades(m, closed, N.donchian(m, "4h"), N.SPREAD)
    td = pd.DataFrame(dict(strategy=1, t_in=d.t_in.values, t_out=d.t_out.values, side=np.where(d.side == "buy", 1, -1), entry=d.entry.values, stop=d.stop.values, usd_001=d.usd_001.values, r=d.r.values))
    return pd.concat([t12, td]).sort_values("t_in").reset_index(drop=True)


def inputs(m, u: pd.DataFrame) -> pd.DataFrame:
    """The 13 inputs, each from bars closed at or before the trade's entry time and from trades closed before it."""
    def frame(tf, step):
        b = m.resample(tf).agg(N.AGG).dropna(); pc = b.close.shift(1)
        tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1); a = tr.rolling(14).mean()
        f = pd.DataFrame(dict(close=b.close, atr=a, trend20=(b.close - b.close.shift(20)) / a, trend120=(b.close - b.close.shift(120)) / a, vol=a / tr.rolling(100).mean(),
                              pos50=(b.close - b.low.rolling(50).min()) / (b.high.rolling(50).max() - b.low.rolling(50).min()), ema50=(b.close - b.close.ewm(span=50, adjust=False).mean()) / a))
        f.index = f.index + pd.Timedelta(step); return f
    h4 = frame("4h", "4h"); d1 = frame("1D", "1D"); T = pd.DatetimeIndex(u.t_in)
    k = np.searchsorted(h4.index.values, T.values, "right") - 1; kd = np.searchsorted(d1.index.values, T.values, "right") - 1
    x = pd.DataFrame(dict(strategy=u.strategy.values.astype(float), side=u.side.values.astype(float), hour=T.hour.astype(float), dow=T.dayofweek.astype(float),
                          stop_atr=(u.entry - u.stop).abs().values / h4.atr.values[k]))
    for c in ("trend20", "trend120", "vol", "pos50", "ema50"):
        x[c] = h4[c].values[k]
    x["day_trend"] = np.where(kd >= 0, d1.ema50.values[np.maximum(kd, 0)], np.nan)
    prev = np.full(len(u), np.nan); loss5 = np.full(len(u), np.nan); tin = u.t_in.values; tout = u.t_out.values; r = u.r.values; s = u.strategy.values
    for i in range(len(u)):
        done = np.flatnonzero((s[:i] == s[i]) & (tout[:i] <= tin[i]))
        if len(done):
            last = done[np.argsort(tout[done])][-5:]; prev[i] = r[last[-1]]; loss5[i] = float((r[last] <= 0).sum())
    x["prev_r"] = prev; x["loss5"] = loss5
    x.loc[k < 0, ["stop_atr", "trend20", "trend120", "vol", "pos50", "ema50"]] = np.nan
    return x[FEATURES]


def walk_forward(u: pd.DataFrame, X: pd.DataFrame, shuffle: bool = False):
    """(scored, keep): scored = trades in years that had a model; keep = scored trades at or above the 30th percentile of training scores."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    yr = u.t_in.dt.year.values; y = (u.r.values > 0).astype(int); V = X.values; rng = np.random.default_rng(0)
    scored = np.zeros(len(u), bool); keep = np.zeros(len(u), bool)
    for Y in range(int(yr.min()), int(yr.max()) + 1):
        tr = u.t_out.values < np.datetime64(f"{Y}-01-01"); te = yr == Y
        if tr.sum() < MIN_TRAIN or not te.any():
            continue
        mdl = HistGradientBoostingClassifier(**MODEL).fit(V[tr], rng.permutation(y[tr]) if shuffle else y[tr])
        cut = np.quantile(mdl.predict_proba(V[tr])[:, 1], SKIP); scored |= te; keep[te] = mdl.predict_proba(V[te])[:, 1] >= cut
    return scored, keep


def skill(u, scored, keep, keep_shuffled) -> dict:
    r = u.r.values; t = u.t_in.values; mid = np.sort(t[scored])[scored.sum() // 2]; f = lambda mk: round(float(r[mk].mean()), 3) if mk.any() else None
    h1 = scored & (t < mid); h2 = scored & (t >= mid)
    d = dict(scored_trades=int(scored.sum()), kept=int(keep.sum()), all_r=f(scored), kept_r=f(keep), skipped_r=f(scored & ~keep), shuffled_kept_r=f(keep_shuffled),
             h1=dict(all=f(h1), kept=f(h1 & keep)), h2=dict(all=f(h2), kept=f(h2 & keep)), split=str(pd.Timestamp(mid).date()))
    d["skill"] = bool(d["h1"]["kept"] - d["h1"]["all"] >= EDGE and d["h2"]["kept"] - d["h2"]["all"] >= EDGE and d["kept_r"] - d["shuffled_kept_r"] >= EDGE)
    return d


def e8(u: pd.DataFrame, risk: float) -> dict:
    sec = lambda s: s.values.astype("datetime64[s]").astype("int64"); u = u.sort_values("t_in")
    rows = pd.DataFrame([E.replay(sec(u.t_in), sec(u.t_out), (u.entry - u.stop).abs().values, u.usd_001.values, int(s.timestamp()), risk, NO_LIMIT, IDLE)
                         for s in E.starts(pd.DatetimeIndex(u.t_in), FIRST, LAST)])
    t = E.tally(rows); t["idle"] = int((rows.outcome == "idle").sum()); return t


def summary(t: pd.DataFrame) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None; eq = t.r.cumsum(); yr = t.groupby(t.t_in.dt.year).r.sum()
    return dict(trades=int(len(t)), per_year=round(len(t) / ((t.t_in.max() - t.t_in.min()).days / 365.25), 1), win=round(float((t.r > 0).mean()), 3), r=f(t.r), total_r=round(float(t.r.sum()), 1),
                worst_drop_r=round(float((eq.cummax() - eq).max()), 1), years_up=int((yr > 0).sum()), years=int(len(yr)), r_2026=round(float(t.r[t.t_in >= "2026-01-01"].sum()), 1), usd=round(float(t.usd_001.sum()), 0))


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7; res = dict(neighbours={})
    for n_in, n_out in NEIGHBOURS:
        sig = N.donchian(m, "4h", n_in, n_out); s = N.stats(N.trades(m, closed, sig, N.SPREAD), weeks); s["r_stress"] = N.stats(N.trades(m, closed, sig, N.STRESS), weeks)["r"]
        res["neighbours"][f"{n_in}/{n_out}"] = s; print(f"Donchian H4 {n_in}/{n_out}", s, flush=True)
    res["donchian_real"] = all(s["r"] > 0 for s in res["neighbours"].values())
    u = universe(m, closed)
    if not res["donchian_real"]:
        u = u[u.strategy == 0].reset_index(drop=True)
    X = inputs(m, u); scored, keep = walk_forward(u, X); _, ks = walk_forward(u, X, shuffle=True)
    res["universe"] = dict(all=summary(u), h12=summary(u[u.strategy == 0]), donchian=summary(u[u.strategy == 1]) if res["donchian_real"] else None)
    res["brain"] = skill(u, scored, keep, ks); print("universe", res["universe"]["all"]); print("brain", res["brain"], flush=True)
    taken = ~scored | keep                                     # before the first model exists the brain takes every trade
    res["e8"] = {f"{risk:.2f}% risk": dict(every_trade=e8(u, risk), brain=e8(u[taken], risk)) for risk in RISKS}
    for k, v in res["e8"].items():
        print(k, v, flush=True)
    u.assign(brain=np.where(~scored, "no model yet", np.where(keep, "take", "skip")), strategy=np.where(u.strategy == 0, "fresh_v long 12h", "Donchian H4"),
             side=np.where(u.side > 0, "buy", "sell"), r=u.r.round(3)).to_csv(CSV, index=False)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
