"""A470: do dated gold-headline sentiments help the ML judge lower-timeframe trades? Trial 618.
Rules: research/validation/news-sentiment-gate-2026-12-10.md section 1 (committed before results, a9065a7).
Data (not in the repo, CC-BY-NC-ND, private measurement only): /tmp/goldnews/data/*.parquet from the HF dataset
SaguaroCapital/sentiment-analysis-in-commodity-market-gold.
Usage (from 07-trading): python3 research/news_sentiment_gate.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402

OUT = HERE.parent / "reports" / "news-sentiment-gate-2026-12-10.json"
NEWS = Path("/tmp/goldnews/data")


def daily(news: pd.DataFrame) -> pd.DataFrame:
    """Per calendar day: sum of headline scores (+1 positive, -1 negative, else 0) and headline count."""
    d = pd.to_datetime(news["Dates"], format="mixed", dayfirst=True, errors="coerce")
    s = news["Price Sentiment"].map({"positive": 1.0, "negative": -1.0}).fillna(0.0)
    g = pd.DataFrame(dict(day=d.dt.normalize(), s=s)).dropna().groupby("day").agg(sum=("s", "sum"), n=("s", "size"))
    return g.reindex(pd.date_range(g.index.min(), g.index.max(), freq="1D"), fill_value=0.0)


def at_entry(g: pd.DataFrame, t_in, side) -> pd.DataFrame:
    """Mean sentiment of the 1 and 5 calendar days strictly before the trade's day (x side), and the 5-day headline count."""
    s1, n1 = g["sum"].shift(1), g["n"].shift(1); s5, n5 = g["sum"].rolling(5).sum().shift(1), g["n"].rolling(5).sum().shift(1)
    day = pd.DatetimeIndex(t_in).normalize()
    f = lambda a, b: (a.reindex(day).values / np.where(b.reindex(day).values > 0, b.reindex(day).values, np.nan))
    return pd.DataFrame(dict(news_sent_1d=side * f(s1, n1), news_sent_5d=side * f(s5, n5), news_n_5d=n5.reindex(day).values))


def main(m1):
    import live_gates as L
    import ml_brain_v2 as V2
    import ml_meta as M
    g = daily(pd.concat([pd.read_parquet(p) for p in sorted(NEWS.glob("*.parquet"))]))
    t = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    t = t[t.strategy.isin(A.LOWER) & (t.t_in >= "2009-01-01") & (t.t_in < "2020-01-01")].sort_values("t_in").reset_index(drop=True)
    F = M.features(L.load(m1), t, M.news_server()); X0 = F[M.FEATS_A].copy(); N = at_entry(g, t.t_in.values, F.side.values)
    X1 = pd.concat([X0, N], axis=1)
    for X in (X0, X1):
        for c in M.CATS:
            X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; mem = t.strategy.values; M.MIN_TRAIN = 250
    p0, _ = V2.walk_forward(X0, y, ti, to, "ensemble"); p1, _ = V2.walk_forward(X1, y, ti, to, "ensemble")
    a0, a1 = V2.within(y, p0, mem), V2.within(y, p1, mem); print("auc", a0, a1, flush=True)
    ctrl = [V2.within(y, V2.walk_forward(X1, y, ti, to, "ensemble", 1000 * s)[0], mem) for s in range(1, 6)]
    res = dict(trades=int(len(t)), headlines=int(g.n.sum()), covered=round(float(N.news_sent_5d.notna().mean()), 3),
               first_test_year=int(pd.DatetimeIndex(ti[~np.isnan(p1)]).year.min()), auc_without=a0, auc_with=a1, gain=round(a1 - a0, 4),
               controls=ctrl, passed=bool(a1 - a0 >= 0.02 and a1 > max(ctrl)))
    OUT.write_text(json.dumps(res, indent=1, default=float)); print(res); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
