"""A471: does live gold-news tone (GDELT) help the ML judge lower-timeframe trades? Trial 619.
Rules: research/validation/news-tone-gate-2026-12-10.md section 1 (committed before results, d085b4f).
Data: gold_news_tone.csv from ea/cloud/news_tone.py (credit: The GDELT Project, https://www.gdeltproject.org/).
Usage (from 07-trading): python3 research/news_tone_gate.py /tmp/gold_m1_stitched_srv.parquet /tmp/gold_news_tone.csv
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402

OUT = HERE.parent / "reports" / "news-tone-gate-2026-12-10.json"
NEWS_F = ["news_tone_1d", "news_tone_5d", "news_vol_rel"]


def load_tone(path) -> pd.DataFrame:
    """CSV day,tone,vol -> one row per calendar day (tone NaN and vol 0 on days without articles)."""
    g = pd.read_csv(path); g["day"] = pd.to_datetime(g["day"], format="%Y.%m.%d"); g = g.set_index("day").sort_index()
    return g.reindex(pd.date_range(g.index.min(), g.index.max(), freq="1D")).assign(vol=lambda d: d.vol.fillna(0.0))


def utc_day(t_server) -> pd.DatetimeIndex:
    """Server time is New York + 7 h (ml_meta.news_server). Returns the UTC calendar day of each time."""
    ny = (pd.DatetimeIndex(t_server) - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    return ny.tz_convert("UTC").tz_localize(None).normalize()


def tone_inputs(g: pd.DataFrame, day, side) -> pd.DataFrame:
    """The 3 inputs, from UTC days strictly before `day`. CMlGate.mqh NewsInputs() does the same from the server file."""
    t1 = g.tone.shift(1).ffill(limit=2); t5 = g.tone.rolling(5, min_periods=1).mean().shift(1)
    v5 = g.vol.rolling(5).sum().shift(1); v30 = g.vol.rolling(30).sum().shift(1)
    rel = (v5 / (v30 / 6.0)).where(v30 > 0)
    r = lambda s: s.reindex(day).values
    ok = ~np.isnan(r(t1)) & ~np.isnan(r(rel))
    return pd.DataFrame({"news_tone_1d": np.where(ok, side * r(t1), np.nan), "news_tone_5d": np.where(ok, side * r(t5), np.nan),
                         "news_vol_rel": np.where(ok, r(rel), np.nan)})


def main(m1, tone_csv):
    import live_gates as L
    import ml_brain_v2 as V2
    import ml_meta as M
    g = load_tone(tone_csv)
    t = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    t = t[t.strategy.isin(A.LOWER) & (t.t_in >= "2009-01-01")].sort_values("t_in").reset_index(drop=True)
    F = M.features(L.load(m1), t, M.news_server()); X0 = F[M.FEATS_A].copy(); day = utc_day(t.t_in.values)
    N = tone_inputs(g, day, F.side.values); X1 = pd.concat([X0, N], axis=1)
    for X in (X0, X1):
        for c in M.CATS:
            X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; mem = t.strategy.values; M.MIN_TRAIN = 250
    has = N.news_tone_1d.notna().values
    p0, _ = V2.walk_forward(X0, y, ti, to, "ensemble"); p1, _ = V2.walk_forward(X1, y, ti, to, "ensemble")
    sc = lambda p: V2.within(y[has], p[has], mem[has])
    a0, a1 = sc(p0), sc(p1); print("auc", a0, a1, flush=True)
    ctrl = []
    for s in range(1, 6):                                              # shuffled-news controls: the same tone days in random order
        gs = g.copy(); ix = np.random.default_rng(s).permutation(len(gs)); gs[["tone", "vol"]] = g[["tone", "vol"]].values[ix]
        Xs = pd.concat([X0, tone_inputs(gs, day, F.side.values)], axis=1); hs = Xs.news_tone_1d.notna().values
        ps, _ = V2.walk_forward(Xs, y, ti, to, "ensemble"); ctrl.append(V2.within(y[has & hs], ps[has & hs], mem[has & hs])); print("ctrl", ctrl[-1], flush=True)
    yr = pd.DatetimeIndex(ti).year.values; ok = has & ~np.isnan(p0) & ~np.isnan(p1); r = t.r.values

    def kept(p):
        k = np.zeros(len(y), bool)
        for Y in np.unique(yr[ok]):                                    # gate I1: base rate = member win rate in the training years
            for m_ in np.unique(mem):
                tr = (to < np.datetime64(f"{Y}-01-01")) & (mem == m_); te = ok & (yr == Y) & (mem == m_)
                if tr.any():
                    k[te] = p[te] >= y[tr].mean()
        return dict(n=int(k.sum()), total_r=round(float(r[k].sum()), 1), avg_r=round(float(r[k].mean()), 4) if k.any() else 0.0)
    k0, k1 = kept(p0), kept(p1)
    m1_pass = bool(a1 - a0 >= 0.02 and a1 > max(ctrl)); m2_pass = bool(k1["total_r"] > k0["total_r"] and k1["avg_r"] > k0["avg_r"])
    res = dict(tone_days=int(g.tone.notna().sum()), tone_from=str(g.index.min().date()), tone_to=str(g.index.max().date()), trades_scored=int(ok.sum()),
               all_r=dict(n=int(ok.sum()), total_r=round(float(r[ok].sum()), 1), avg_r=round(float(r[ok].mean()), 4)),
               auc_without=a0, auc_with=a1, gain=round(a1 - a0, 4), controls=ctrl, m1_pass=m1_pass, gate_23=k0, gate_26=k1, m2_pass=m2_pass,
               verdict="helps" if (m1_pass and m2_pass) else "no proven gain; in the demo bot by CEO decision")
    OUT.write_text(json.dumps(res, indent=1, default=float)); print(res); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
