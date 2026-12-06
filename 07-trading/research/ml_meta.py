"""A426: meta-labeling on the all-timeframes brain (Lopez de Prado, AFML ch. 3). The brain picks the side; a LightGBM
model grades each signal from data known before entry; optional Chronos-2 (Hugging Face, amazon/chronos-2) forecast
features. Walk-forward by year, shuffled-label controls, funded-account simulator (A422).

Rules: research/validation/ml-brain-2026-12-06.md section 0 (committed before results, bc3d3b4).
Usage (from 07-trading):
  python3 research/ml_meta.py features /tmp/gold_m1_stitched_srv.parquet   # features + Chronos-2 cache
  python3 research/ml_meta.py run                                          # walk-forward, controls, money
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))

ALL = HERE / "validation" / "all-timeframes-brain-trades-2009-2026.csv"
EVENTS = Path("/tmp/hfdata/data/events/high_impact_events.csv")
FEAT = Path("/tmp/ml_meta_features.parquet")
CHRONOS = Path("/tmp/ml_meta_chronos2.npz")
OUT = HERE.parent / "reports" / "ml-brain-2026-12-06.json"
CSV = HERE / "validation" / "ml-brain-trades-2012-2026.csv"
SESSION = ("12h buy", "Donchian H4", "News drift")
MEMBERS = ["12h buy", "Donchian H4", "Donchian H1 (H4 trend, Asia/London)", "Donchian M30 (H4 trend, Asia/London)",
           "X 15min entry, H4 exit", "X 5min entry, H4 exit", "News drift"]
AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}
PARAMS = dict(objective="binary", n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=50,
              colsample_bytree=0.8, subsample=0.8, subsample_freq=1, random_state=7, verbose=-1, n_jobs=2)
MIN_TRAIN, LOOKBACK, CTX, HORIZON = 1000, 20, 512, 24
FEATS_A = ["member", "side", "session", "hour", "weekday", "stop_usd", "stop_atr", "atr_pct", "adx_d1", "sma50_atr",
           "sma200_atr", "ret_1h", "ret_4h", "ret_1d", "ret_5d", "ret_20d", "h4_state", "h4_age", "vol_ratio",
           "hrs_since_news", "hrs_to_news", "member_last20", "brain_last20"]
FEATS_C = ["c2_med_atr", "c2_band_atr", "c2_pos"]
FEATS_B = FEATS_A + FEATS_C
CATS = ["member", "session"]


# ---------- features (data strictly before the entry minute) ----------

def wilder_atr(h, l, c, n=14) -> np.ndarray:
    pc = np.r_[np.nan, c[:-1]]; tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    return pd.Series(tr).rolling(n).mean().values


def news_server(path=EVENTS) -> np.ndarray:
    """High-impact US releases in server time (New York + 7 h), sorted."""
    e = pd.read_csv(path); t = pd.to_datetime(e.event_et, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    return np.sort(t.values.astype("datetime64[s]"))


def past_mean(t_in, t_out, r, group, k=LOOKBACK) -> np.ndarray:
    """Mean R of the last k trades of the same group whose exit is before this entry (0 when none)."""
    out = np.zeros(len(r))
    for g in np.unique(group):
        ix = np.flatnonzero(group == g); o = np.argsort(t_out[ix], kind="stable"); to = t_out[ix][o]; cs = np.r_[0.0, np.cumsum(r[ix][o])]
        n = np.searchsorted(to, t_in[ix], side="left"); lo = np.maximum(n - k, 0)
        out[ix] = np.where(n > 0, (cs[n] - cs[lo]) / np.maximum(n - lo, 1), 0.0)
    return out


def features(m: pd.DataFrame, t: pd.DataFrame, news: np.ndarray) -> pd.DataFrame:
    import brain_enhance as BE
    import scalp_trend as S
    idx = m.index.values; c1 = m.close.values; ti = t.t_in.values
    i0 = np.searchsorted(idx, ti, side="left") - 1; c0 = c1[np.maximum(i0, 0)]                               # last close before entry
    side = np.where(t.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1.0, -1.0)
    d = m.resample("1D").agg(AGG).dropna(); known = (d.index + pd.Timedelta(days=1)).values
    atr = wilder_atr(d.high.values, d.low.values, d.close.values); adx = BE.adx(d.high.values, d.low.values, d.close.values)
    s50 = d.close.rolling(50).mean().values; s200 = d.close.rolling(200).mean().values
    j = np.searchsorted(known, ti, side="right") - 1; jj = np.maximum(j, 0); A = np.where(j >= 0, atr[jj], np.nan)

    def back(delta):
        k = np.searchsorted(idx, ti - np.timedelta64(int(delta.total_seconds()), "s"), side="left") - 1
        return np.where(k >= 0, side * (c0 - c1[np.maximum(k, 0)]) / A, np.nan)

    times, state = S.h4_state(m); k4 = np.searchsorted(times, ti, side="right") - 1; st = np.where(k4 >= 0, state[np.maximum(k4, 0)], 0)
    start = np.zeros(len(state), np.int64)
    for i in range(1, len(state)):
        start[i] = start[i - 1] if state[i] == state[i - 1] else i
    age = np.where(k4 >= 0, k4 - start[np.maximum(k4, 0)], 0)
    c5 = m.close.resample("5min").last().dropna(); lr = np.log(c5).diff()
    v1 = lr.rolling(288).std().values; v20 = lr.rolling(5760).std().values; k5 = np.searchsorted((c5.index + pd.Timedelta("5min")).values, ti, side="right") - 1
    vr = np.where(k5 >= 0, v1[np.maximum(k5, 0)] / v20[np.maximum(k5, 0)], np.nan)
    tis = ti.astype("datetime64[s]"); kn = np.searchsorted(news, tis, side="right")
    since = np.where(kn > 0, (tis - news[np.maximum(kn - 1, 0)]).astype(np.int64) / 3600, 720.0)
    until = np.where(kn < len(news), (news[np.minimum(kn, len(news) - 1)] - tis).astype(np.int64) / 3600, 720.0)
    sec = lambda x: x.astype("datetime64[s]").astype(np.int64); r = t.r.values.astype(float)
    hour = pd.DatetimeIndex(ti).hour.values
    return pd.DataFrame(dict(
        member=pd.Categorical(t.strategy, categories=MEMBERS).codes, side=side, session=np.where(hour < 10, 0, np.where(hour < 16, 1, 2)), hour=hour,
        weekday=pd.DatetimeIndex(ti).weekday.values, stop_usd=(t.entry - t.stop).abs().values, stop_atr=(t.entry - t.stop).abs().values / A,
        atr_pct=A / c0 * 100, adx_d1=np.where(j >= 0, adx[jj], np.nan), sma50_atr=side * (c0 - np.where(j >= 0, s50[jj], np.nan)) / A,
        sma200_atr=side * (c0 - np.where(j >= 0, s200[jj], np.nan)) / A, ret_1h=back(pd.Timedelta("1h")), ret_4h=back(pd.Timedelta("4h")),
        ret_1d=back(pd.Timedelta("1D")), ret_5d=back(pd.Timedelta("5D")), ret_20d=back(pd.Timedelta("20D")), h4_state=side * st, h4_age=age,
        vol_ratio=vr, hrs_since_news=np.minimum(since, 720.0), hrs_to_news=np.minimum(until, 720.0),
        member_last20=past_mean(sec(ti), sec(t.t_out.values), r, t.strategy.values), brain_last20=past_mean(sec(ti), sec(t.t_out.values), r, np.zeros(len(r)))),
        index=t.index)


def chronos2(m: pd.DataFrame, t: pd.DataFrame, batch=64) -> np.ndarray:
    """Chronos-2 zero-shot on the last 512 H1 closes before entry, 24 h ahead: (q10, q50, q90, last close) per trade."""
    import torch
    from chronos import Chronos2Pipeline
    p = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cpu")
    h1 = m.close.resample("1h").last().dropna(); known = (h1.index + pd.Timedelta("1h")).values; v = h1.values.astype("float32")
    j = np.searchsorted(known, t.t_in.values, side="right") - 1; out = np.full((len(t), 4), np.nan, "float32")
    ok = np.flatnonzero(j >= CTX - 1)
    for s in range(0, len(ok), batch):
        b = ok[s:s + batch]; ctx = [torch.tensor(v[j[i] - CTX + 1:j[i] + 1]) for i in b]
        q, _ = p.predict_quantiles(ctx, prediction_length=HORIZON, quantile_levels=[0.1, 0.5, 0.9])
        for i, x in zip(b, q):
            out[i, :3] = x[0, -1, :].numpy(); out[i, 3] = v[j[i]]
        if s // batch % 20 == 0:
            print("chronos", s, len(ok), flush=True)
    return out


def chronos_feats(q: np.ndarray, side: np.ndarray, atr_usd: np.ndarray) -> pd.DataFrame:
    q10, q50, q90, last = q.T; band = q90 - q10
    return pd.DataFrame(dict(c2_med_atr=side * (q50 - last) / atr_usd, c2_band_atr=band / atr_usd, c2_pos=np.where(band > 0, side * (q50 - last) / band, 0.0)))


# ---------- walk-forward ----------

def shuffle_within(y: np.ndarray, member: np.ndarray, year: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed); out = y.copy()
    for g in set(zip(member.tolist(), year.tolist())):
        ix = np.flatnonzero((member == g[0]) & (year == g[1])); out[ix] = y[rng.permutation(ix)]
    return out


def walk_forward(X: pd.DataFrame, y: np.ndarray, t_in, t_out, shuffle_seed=None) -> tuple[np.ndarray, np.ndarray]:
    """(p, base): out-of-sample probability and the member's training win rate, NaN where not tested."""
    import lightgbm as lgb
    yr = pd.DatetimeIndex(t_in).year.values; p = np.full(len(y), np.nan); base = np.full(len(y), np.nan)
    for Y in range(int(yr.min()) + 1, int(yr.max()) + 1):
        cut = np.datetime64(f"{Y}-01-01"); tr = t_out < cut; te = yr == Y
        if tr.sum() < MIN_TRAIN or not te.any():
            continue
        yt = y[tr] if shuffle_seed is None else shuffle_within(y[tr], X.member.values[tr], yr[tr], shuffle_seed + Y)
        mdl = lgb.LGBMClassifier(**PARAMS).fit(X[tr], yt, categorical_feature=[c for c in CATS if c in X.columns])
        p[te] = mdl.predict_proba(X[te])[:, 1]
        br = pd.Series(yt).groupby(X.member.values[tr]).mean(); base[te] = X.member[te].map(br).fillna(float(np.mean(yt))).values
    return p, base


def auc(y, p) -> float:
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, p))


def skill(y, p, t_in) -> dict:
    ok = ~np.isnan(p); yr = pd.DatetimeIndex(t_in).year.values
    by = {int(Y): round(auc(y[ok & (yr == Y)], p[ok & (yr == Y)]), 4) for Y in np.unique(yr[ok]) if len(set(y[ok & (yr == Y)])) == 2}
    return dict(auc=round(auc(y[ok], p[ok]), 4), years=len(by), years_above_half=sum(v > 0.5 for v in by.values()), by_year=by)


def use(t: pd.DataFrame, p, base, how: str) -> pd.DataFrame:
    ok = ~np.isnan(p); u = t[ok].copy(); pp, bb = p[ok], base[ok]
    if how == "filter":
        return u[pp >= bb].reset_index(drop=True)
    return u.assign(w=u.w * np.minimum(2.0, pp / bb)).reset_index(drop=True)


# ---------- money ----------

def funded(t: pd.DataFrame, first: str, size: float, risk: float) -> dict:
    import e8_account as E
    import e8_funded as F
    ar = F.arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), first, F.LAST)]
    rows = pd.DataFrame([F.simulate(*ar[:4], s0, size, risk, ar[4], False, 0.04) for s0 in st]); return F.tally(rows, size)


def money(t: pd.DataFrame, first: str) -> dict:
    import brain_v7 as B7
    return dict(B7.wsummary(t), f100k_050=funded(t, first, 100_000.0, 0.50), f10k_030=funded(t, first, 10_000.0, 0.30))


def run():
    t = pd.read_csv(ALL, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True)
    F_ = pd.read_parquet(FEAT); assert len(F_) == len(t)
    q = np.load(CHRONOS)["q"]; XA = F_[FEATS_A].copy(); XB = pd.concat([XA, chronos_feats(q, F_.side.values, F_.stop_usd.values / F_.stop_atr.values)], axis=1)
    for X in (XA, XB):
        for c in CATS:
            X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; res = dict(n=len(t), sets={}, controls={})
    preds = {}
    for name, X in (("A", XA), ("B", XB)):
        p, b = walk_forward(X, y, ti, to); preds[name] = (p, b); res["sets"][name] = skill(y, p, ti)
        res["controls"][name] = [skill(y, walk_forward(X, y, ti, to, 1000 * s)[0], ti)["auc"] for s in range(1, 6)]
        print(name, res["sets"][name]["auc"], res["controls"][name], flush=True)
    first_year = int(pd.DatetimeIndex(ti[~np.isnan(preds["A"][0])]).year.min()); first = f"{first_year}-01-01"; res["first_test_year"] = first_year
    tt = t[t.t_in >= first]; sess = tt[tt.strategy.isin(SESSION)].assign(w=1.0)
    res["session brain"] = money(sess, first); res["all-timeframes brain"] = money(tt, first); print("session", res["session brain"]["f100k_050"]["mean_paid"], flush=True)
    res["trials"] = {}
    for name in ("A", "B"):
        for how in ("filter", "resize"):
            k = f"{name}-{how}"; u = use(t, *preds[name], how); s = res["sets"][name]; ctrl = max(res["controls"][name])
            mo = money(u, first); sk = s["auc"] > 0.53 and s["auc"] > ctrl and s["years_above_half"] >= 2 * s["years"] / 3
            ses = res["session brain"]
            mn = mo["f100k_050"]["mean_paid"] > ses["f100k_050"]["mean_paid"] and mo["f100k_050"]["lost_share"] <= 0.10
            sf = mo["f10k_030"]["lost"] <= ses["f10k_030"]["lost"]
            res["trials"][k] = dict(money=mo, skill_ok=bool(sk), money_ok=bool(mn), safety_ok=bool(sf), passed=bool(sk and mn and sf)); print(k, res["trials"][k]["passed"], mo["f100k_050"]["mean_paid"], flush=True)
            u.assign(r=u.r.round(3)).to_csv(HERE / "validation" / f"ml-brain-{k}-trades.csv", index=False) if k == "A-filter" else None
    win = [k for k, v in res["trials"].items() if v["passed"]]; res["pick"] = max(win, key=lambda k: res["trials"][k]["money"]["f100k_050"]["mean_paid"]) if win else None
    res["shippable"] = bool(res["pick"] and res["pick"].startswith("A"))
    import lightgbm as lgb                                                       # importance of the final model on all data (for the report)
    mdl = lgb.LGBMClassifier(**PARAMS).fit(XA, y, categorical_feature=CATS); g = mdl.booster_.feature_importance("gain")
    res["importance_A"] = {f: round(float(v / g.sum()), 3) for f, v in sorted(zip(FEATS_A, g), key=lambda z: -z[1])}
    OUT.write_text(json.dumps(res, indent=1, default=float)); print("pick", res["pick"]); return 0


def build(path):
    import live_gates as L
    m = L.load(path); t = pd.read_csv(ALL, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True)
    f = features(m, t, news_server()); f.to_parquet(FEAT); print("features", f.shape, f.isna().mean().round(3).to_dict(), flush=True)
    np.savez(CHRONOS, q=chronos2(m, t)); print("chronos done", flush=True); return 0


if __name__ == "__main__":
    sys.exit(build(sys.argv[2]) if sys.argv[1] == "features" else run())
