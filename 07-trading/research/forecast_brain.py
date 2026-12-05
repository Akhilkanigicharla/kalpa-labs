"""A408: our own forecasting brain on M5 / M15 / H1: 22 inputs (price, tick volume, event clock, H4 trend), boosted trees,
direction 4 bars ahead, walk-forward with a shuffled-label control, then a trading rule.

Rules: research/validation/forecast-brain-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/forecast_brain.py /tmp/mq/5m
Research only, not investment advice."""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402
from winner_anatomy import utc_to_srv  # noqa: E402

OUT = HERE.parent / "reports" / "forecast-brain-2026-12-05.json"
TFS, HORIZON, TRAIN_YEARS, FIRST_YEAR, TOP = ("5min", "15min", "1h"), 4, 5, 2014, 0.90
MODEL = dict(max_iter=100, max_leaf_nodes=31, min_samples_leaf=200, learning_rate=0.05, random_state=0)
FEATURES = ["ret1", "ret2", "ret4", "ret8", "ret16", "ret48", "range", "body", "pos50", "ema20", "ema50", "vol_regime",
            "v_rel", "v_max8", "v_spikes8", "v_up_share8", "v_trend", "ev_since", "ev_next", "hour", "dow", "h4_state"]


def load5(folder: str) -> pd.DataFrame:
    """The broker's 5-minute bars with tick volume, indexed by server time (the export is stamped server time - 2 h)."""
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{folder}/*.parquet"))], ignore_index=True)
    d.index = pd.to_datetime(d.time.values + 7200, unit="s"); d = d[["open", "high", "low", "close", "volume"]].sort_index()
    return d[~d.index.duplicated()].loc["2009-01-01":]


def events_srv(first, last) -> np.ndarray:
    ev = pd.read_csv(L.EVENTS); eu = pd.DatetimeIndex(pd.to_datetime(ev.event_utc, utc=True).dt.tz_localize(None)).append(L.extra_events(first, last))
    return np.sort(utc_to_srv(eu).values)


def inputs(b: pd.DataFrame, step: str, ev: np.ndarray, h4_times, h4_state) -> pd.DataFrame:
    """One row per bar; every column uses that bar and earlier bars only, plus the published event calendar."""
    c, o, h, l, v = b.close, b.open, b.high, b.low, b.volume; pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1); a = tr.rolling(14).mean()
    x = pd.DataFrame(index=b.index)
    for n in (1, 2, 4, 8, 16, 48):
        x[f"ret{n}"] = (c - c.shift(n)) / a
    rng = (h - l); x["range"] = rng / a; x["body"] = ((c - o) / rng.where(rng > 0)).fillna(0.0)
    lo50 = l.rolling(50).min(); hi50 = h.rolling(50).max(); x["pos50"] = (c - lo50) / (hi50 - lo50).where(hi50 > lo50)
    x["ema20"] = (c - c.ewm(span=20, adjust=False).mean()) / a; x["ema50"] = (c - c.ewm(span=50, adjust=False).mean()) / a; x["vol_regime"] = a / tr.rolling(100).mean()
    vm = v.rolling(96).mean(); rel = v / vm.where(vm > 0); x["v_rel"] = rel; x["v_max8"] = rel.rolling(8).max(); x["v_spikes8"] = (rel > 3).rolling(8).sum()
    v8 = v.rolling(8).sum(); x["v_up_share8"] = (v.where(c > o, 0.0)).rolling(8).sum() / v8.where(v8 > 0); x["v_trend"] = v.rolling(8).mean() / vm.where(vm > 0)
    end = (b.index + pd.Timedelta(step)).values; j = np.searchsorted(ev, end, "right"); day = np.timedelta64(1440, "m")
    since = np.where(j > 0, end - ev[np.maximum(j - 1, 0)], day); nxt = np.where(j < len(ev), ev[np.minimum(j, len(ev) - 1)] - end, day)
    x["ev_since"] = np.minimum(since, day) / np.timedelta64(1, "m"); x["ev_next"] = np.minimum(nxt, day) / np.timedelta64(1, "m")
    e = pd.DatetimeIndex(end); x["hour"] = e.hour.astype(float); x["dow"] = e.dayofweek.astype(float)
    k = np.searchsorted(h4_times, end, "right") - 1; x["h4_state"] = np.where(k >= 0, h4_state[np.maximum(k, 0)], 0).astype(float)
    return x[FEATURES]


def walk_forward(X: pd.DataFrame, c: np.ndarray, end: np.ndarray, shuffle: bool = False, y=None, known=None) -> np.ndarray:
    """Out-of-sample P(close 4 bars ahead > close), NaN where there is no model. Trained on the TRAIN_YEARS before each year.
    A409: another 0/1 target can be passed as y (NaN = not used) with `known`, the time each answer is known."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    n = len(c)
    if y is None:
        y = np.full(n, np.nan); y[:n - HORIZON] = (c[HORIZON:] > c[:n - HORIZON]).astype(float)
        known = np.empty(n, dtype="datetime64[ns]"); known[:n - HORIZON] = end[HORIZON:]; known[n - HORIZON:] = np.datetime64("2262-01-01")      # when the label is known
    V = X.values; ok = ~np.isnan(V).any(axis=1); p = np.full(n, np.nan); yr = pd.DatetimeIndex(end).year.values; rng = np.random.default_rng(0)
    for Y in range(FIRST_YEAR, int(yr.max()) + 1):
        start = np.datetime64(f"{Y}-01-01"); tr = ok & ~np.isnan(y) & (known < start) & (end >= np.datetime64(f"{Y - TRAIN_YEARS}-01-01")); te = ok & (yr == Y)
        if tr.sum() < 5000 or not te.any():
            continue
        yt = y[tr].astype(int); m = HistGradientBoostingClassifier(**MODEL).fit(V[tr], rng.permutation(yt) if shuffle else yt); p[te] = m.predict_proba(V[te])[:, 1]
    return p


def accuracy(p, c, end) -> dict:
    n = len(c); act = np.zeros(n); act[:n - HORIZON] = np.sign(c[HORIZON:] - c[:n - HORIZON]); has = ~np.isnan(p) & (act != 0); has[n - HORIZON:] = False
    conf = np.abs(p - 0.5); top = has & (conf >= np.nanquantile(conf[has], 0.90)); hit = np.sign(p - 0.5) == act
    def part(mk):
        return dict(n=int(mk.sum()), model=round(float(hit[mk].mean()), 4) if mk.any() else None, always_up=round(float((act[mk] > 0).mean()), 4) if mk.any() else None)
    return dict(all=part(has), first_half=part(has & (end < np.datetime64(N.SPLIT))), second_half=part(has & (end >= np.datetime64(N.SPLIT))),
                last_two_years=part(has & (end >= np.datetime64(N.RECENT))), most_confident_10pct=part(top))


def rule(m5, b, p, step) -> pd.DataFrame:
    """Confidence above the 90th percentile of all earlier forecasts: enter with the forecast, stop 2 x ATR(20), out after 4 bars."""
    pc = b.close.shift(1); atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().values
    conf = pd.Series(np.abs(p - 0.5)); thr = conf.expanding(min_periods=2000).quantile(TOP).shift(1).values     # NaNs (no model) are skipped by pandas
    go = (conf.values > thr) & ~np.isnan(p) & ~np.isnan(atr) & (p != 0.5); st = pd.Timedelta(step); end = b.index[go] + st
    return N._sig(N._at(m5, end), np.where(p[go] > 0.5, 1, -1), N._at(m5, end + HORIZON * st), stop_dist=2.0 * atr[go])


def main(folder):
    m5 = load5(folder); gs, ge = L.gates(m5, extended=True); closed = N.closed_mask(m5, gs, ge); ev = events_srv(m5.index[0], m5.index[-1]); h4t, h4s = S.h4_state(m5)
    weeks = (m5.index[-1] - pd.Timestamp(f"{FIRST_YEAR}-01-01")).days / 7; res = dict(bars=int(len(m5)), volume_zero_share=round(float((m5.volume <= 0).mean()), 4), tf={})
    for tf in TFS:
        b = m5 if tf == "5min" else m5.resample(tf).agg({**N.AGG, "volume": "sum"}).dropna(subset=["close"]); X = inputs(b, tf, ev, h4t, h4s)
        c = b.close.values; end = (b.index + pd.Timedelta(tf)).values; out = {}
        for name, shuffle in (("model", False), ("control", True)):
            p = walk_forward(X, c, end, shuffle); sig = rule(m5, b, p, tf); t = N.trades(m5, closed, sig, N.SPREAD); s = N.stats(t, weeks)
            s["r_stress"] = N.stats(N.trades(m5, closed, sig, N.STRESS), weeks)["r"]; s["pass"] = N.passes(s); out[name] = dict(accuracy=accuracy(p, c, end), rule=s)
            print(tf, name, "accuracy", out[name]["accuracy"]); print(tf, name, "rule", s, flush=True)
        out["passes"] = bool(out["model"]["rule"]["pass"] and not out["control"]["rule"]["pass"]); res["tf"][tf] = out
    res["anything_passed"] = any(v["passes"] for v in res["tf"].values()); print("anything passed:", res["anything_passed"]); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
