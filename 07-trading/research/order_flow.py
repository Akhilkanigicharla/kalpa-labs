"""A436: order-flow proxies from free XAU/USD tick quotes (Hugging Face CarlosSilva1/xauusd-ticks, CC-BY-4.0) and two
tests: extra ML inputs for the brain's grade, and a tick-delta continuation strategy.

Rules: research/validation/order-flow-2026-12-07.md section 0 (committed before the data was read, d082fa6).
Usage (from 07-trading): python3 -I research/order_flow.py /tmp/xau_ticks /tmp/gold_m1_stitched_srv.parquet
(-I: the tick files are downloaded data; nothing is imported from their folder.)
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))

CACHE = Path("/tmp/of_m1.parquet")
OUT = HERE.parent / "reports" / "order-flow-2026-12-07.json"
V = HERE / "validation"
SPLIT, RECENT, START = "2024-01-01", "2024-05-24", "2021-07-01"
OF_FEATS = ["of_delta60", "of_delta15", "of_imb60", "of_act60"]


def to_server(ts_utc: pd.Series) -> pd.Series:
    """UTC -> broker server time (New York + 7 h), naive."""
    return ts_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)


def minute_bars(ticks: pd.DataFrame) -> pd.DataFrame:
    """Per server-time minute: tick count, tick delta (sum of the sign of mid changes), mean quote imbalance, mean spread."""
    t = ticks.sort_values("timestamp"); mid = (t.bid_price.values + t.ask_price.values) / 2
    sgn = np.sign(np.diff(mid, prepend=mid[0])); bv, av = t.bid_volume.values, t.ask_volume.values
    imb = np.where(bv + av > 0, (bv - av) / np.where(bv + av > 0, bv + av, 1), 0.0)
    m = to_server(t.timestamp).dt.floor("min").values
    g = pd.DataFrame(dict(m=m, n=1, delta=sgn, imb=imb, spread=t.ask_price.values - t.bid_price.values)).groupby("m")
    return pd.DataFrame(dict(n=g.n.sum(), delta=g.delta.sum(), imb=g.imb.mean(), spread=g.spread.mean()))


def build(folder: str) -> pd.DataFrame:
    if CACHE.exists():
        return pd.read_parquet(CACHE)
    parts = []
    for f in sorted(Path(folder).glob("year=*/month=*/*.parquet")):
        parts.append(minute_bars(pd.read_parquet(f, columns=["timestamp", "bid_price", "ask_price", "bid_volume", "ask_volume"])))
        print(f.name, len(parts[-1]), flush=True)
    m = pd.concat(parts); m = m.groupby(level=0).agg(dict(n="sum", delta="sum", imb="mean", spread="mean")).sort_index()
    m.to_parquet(CACHE); return m


def at_entry(of: pd.DataFrame, t_in: np.ndarray, side: np.ndarray) -> pd.DataFrame:
    """Order-flow inputs from minutes strictly before the entry minute, side-signed."""
    idx = of.index.values; cn = np.r_[0, np.cumsum(of.n.values)]; cd = np.r_[0.0, np.cumsum(of.delta.values)]
    ci = np.r_[0.0, np.cumsum(of.imb.values)]; cm = np.arange(len(of) + 1)

    def win(minutes):
        hi = np.searchsorted(idx, t_in, side="left"); lo = np.searchsorted(idx, t_in - np.timedelta64(minutes, "m"), side="left")
        return lo, hi

    lo60, hi = win(60); lo15, _ = win(15); n60 = cn[hi] - cn[lo60]; n15 = cn[hi] - cn[np.searchsorted(idx, t_in - np.timedelta64(15, "m"), side="left")]
    d60 = (cd[hi] - cd[lo60]) / np.maximum(n60, 1); d15 = (cd[hi] - cd[lo15]) / np.maximum(n15, 1)
    i60 = (ci[hi] - ci[lo60]) / np.maximum(cm[hi] - cm[lo60], 1)
    hourly = pd.Series(of.n.values, index=of.index).resample("1h").sum(); med = hourly.rolling(24 * 20, min_periods=24 * 5).median().shift(1)
    act = n60 / med.reindex(pd.DatetimeIndex(t_in).floor("h"), method="ffill").values
    return pd.DataFrame(dict(of_delta60=side * d60, of_delta15=side * d15, of_imb60=side * i60, of_act60=act))


def trial_ml(of: pd.DataFrame, m1: str) -> dict:
    import ml_brain_v2 as V2
    import ml_meta as M
    import live_gates as L
    rel = pd.read_csv(V / "release-v1.0.1-trades.csv", parse_dates=["t_in", "t_out"])
    w = pd.read_csv(V / "world-cup-williams-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]).assign(strategy="Williams breakout", w=1.0)
    t = pd.concat([rel[["strategy", "t_in", "t_out", "side", "entry", "stop", "r"]], w[["strategy", "t_in", "t_out", "side", "entry", "stop", "r"]]])
    t = t[(t.t_in >= START) & (t.t_in <= of.index.max())].sort_values("t_in").reset_index(drop=True)
    M.MEMBERS = list(dict.fromkeys(M.MEMBERS + ["Williams breakout"]))
    F = M.features(L.load(m1), t, M.news_server()); side = F.side.values
    O = at_entry(of, t.t_in.values, side); X0 = F[M.FEATS_A].copy(); X1 = pd.concat([X0, O], axis=1)
    for X in (X0, X1):
        for c in M.CATS:
            X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; mem = t.strategy.values
    M.MIN_TRAIN = 250                                                    # five years of data: first test year 2023 (section 0)
    p0, _ = V2.walk_forward(X0, y, ti, to, "ensemble"); p1, _ = V2.walk_forward(X1, y, ti, to, "ensemble")
    a0, a1 = V2.within(y, p0, mem), V2.within(y, p1, mem); ctrl = [V2.within(y, V2.walk_forward(X1, y, ti, to, "ensemble", 1000 * s)[0], mem) for s in range(1, 6)]
    first = int(pd.DatetimeIndex(ti[~np.isnan(p1)]).year.min())
    return dict(trades=int(len(t)), first_test_year=first, auc_without=a0, auc_with=a1, gain=round(a1 - a0, 4), controls=ctrl, passed=bool(a1 - a0 >= 0.02 and a1 > max(ctrl)))


def trial_strategy(of: pd.DataFrame, m1: str) -> dict:
    import live_gates as L
    import new_families as N
    m = L.load(m1); m = m[m.index >= START]; gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    h = m.resample("1h").agg(N.AGG).dropna(); pc = h.close.shift(); tr = np.maximum(h.high - h.low, np.maximum((h.high - pc).abs(), (h.low - pc).abs()))
    atr = tr.rolling(14).mean(); d60 = pd.Series(of.delta.values, index=of.index).resample("1h").sum()
    z = d60 / d60.rolling(24 * 20, min_periods=24 * 5).std().shift(1); ends = h.index + pd.Timedelta("1h")
    zz = z.reindex(h.index).values; sig = np.where(zz > 2, 1, np.where(zz < -2, -1, 0)); ok = (sig != 0) & np.isfinite(atr.values)
    ei = N._at(m, ends[ok]); xi = N._at(m, ends[ok] + pd.Timedelta("4h")); keep = (ei < len(m)) & (xi < len(m))
    s = N._sig(ei[keep], sig[ok][keep], xi[keep], stop_dist=2.0 * atr.values[ok][keep])
    t = N.trades(m, closed, s, N.SPREAD); t2 = N.trades(m, closed, s, N.STRESS)
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    res = dict(trades=int(len(t)), win=f(t.r > 0), r=f(t.r), r_h1=f(t.r[t.t_in < SPLIT]), r_h2=f(t.r[t.t_in >= SPLIT]), r_recent=f(t.r[t.t_in >= RECENT]), r_stress=f(t2.r))
    res["passed"] = bool(res["trades"] >= 200 and all(res[k] is not None and res[k] > 0 for k in ("r_h1", "r_h2", "r_recent", "r_stress"))); return res


def main(folder, m1):
    of = build(folder); res = dict(minutes=int(len(of)), first=str(of.index.min()), last=str(of.index.max()), ticks=int(of.n.sum()))
    print(res, flush=True)
    res["strategy"] = trial_strategy(of, m1); print("strategy", res["strategy"], flush=True)
    res["ml"] = trial_ml(of, m1); print("ml", res["ml"], flush=True)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
