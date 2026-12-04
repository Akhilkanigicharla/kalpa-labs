"""A364 Test C: "only take trades that win" - walk-forward gradient-boosting filter on the bot's 21-year trades.

Pass rule: research/validation/probe-scalp-test-2026-12-04.md section 0, Test C (written before results).
Features use only H1 bars that closed before the entry bar opened. Train on all earlier years, test the next
year, 2012 onward. Skip trades whose predicted win chance is in the lowest third of the training predictions.
Usage: python3 research/ml_filter.py /tmp/wa21_1x.pkl. Research only, not investment advice."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))


def h1_features(h: pd.DataFrame) -> pd.DataFrame:
    c = h.close
    pc = c.shift()
    tr = pd.concat([h.high - h.low, (h.high - pc).abs(), (h.low - pc).abs()], axis=1).max(axis=1)
    a = tr.rolling(14).mean()
    f = pd.DataFrame(index=h.index)
    for n in (1, 6, 24, 120):
        f[f"ret{n}"] = (c / c.shift(n) - 1) / (a / c)
    f["atr_ratio"] = a / a.rolling(500).median()
    for n in (20, 50, 200):
        f[f"ema{n}"] = (c - c.ewm(span=n, adjust=False).mean()) / a
    f["range24"] = (h.high.rolling(24).max() - h.low.rolling(24).min()) / a
    return f.shift(1)                       # value at bar t uses bars up to t-1 only


def main(pkl: str) -> int:
    t = pickle.loads(Path(pkl).read_bytes())
    t = (t[0] if isinstance(t, tuple) else t).sort_values("t_in", kind="mergesort").reset_index(drop=True)
    import long_history_test as L
    h = L.gold()
    f = h1_features(h)
    X = f.reindex(pd.DatetimeIndex(t.t_in).floor("h"), method="ffill").reset_index(drop=True)
    X["hour"] = pd.DatetimeIndex(t.t_in).hour
    X["dow"] = pd.DatetimeIndex(t.t_in).dayofweek
    X["side"] = t.side.values
    X["strat"] = t.strategy.astype("category").cat.codes.values
    y = (t.r > 0.05).astype(int).values
    yr = pd.DatetimeIndex(t.t_in).year.values
    rows, keep_all = [], np.ones(len(t), bool)
    for Y in range(2012, int(yr.max()) + 1):
        tr, te = yr < Y, yr == Y
        if te.sum() < 50:
            continue
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                             categorical_features=[X.columns.get_loc("strat")], random_state=0)
        clf.fit(X[tr], y[tr])
        cut = np.quantile(clf.predict_proba(X[tr])[:, 1], 1 / 3)
        k = clf.predict_proba(X[te])[:, 1] >= cut
        keep_all[np.where(te)[0]] = k
        r = t.r.values[te]
        rows.append(dict(year=Y, trades=int(te.sum()), kept=int(k.sum()), avg_r_all=round(float(r.mean()), 4),
                         avg_r_kept=round(float(r[k].mean()), 4), total_r_all=round(float(r.sum()), 1),
                         total_r_kept=round(float(r[k].sum()), 1)))
        print(rows[-1], flush=True)
    d = pd.DataFrame(rows)
    better = int(((d.avg_r_kept - d.avg_r_all) >= 0.03).sum())
    res = dict(years=rows, years_better_by_0_03R=f"{better}/{len(d)}", total_r_all=round(float(d.total_r_all.sum()), 1),
               total_r_kept=round(float(d.total_r_kept.sum()), 1),
               win_pct_all=round(float((t.r[yr >= 2012] > 0.05).mean() * 100), 1),
               win_pct_kept=round(float((t.r[(yr >= 2012) & keep_all] > 0.05).mean() * 100), 1))
    res["pass"] = bool(better >= 10 and res["total_r_kept"] >= res["total_r_all"])
    (HERE.parent / "reports" / "ml-filter-2026-12-04.json").write_text(json.dumps(res, indent=1))
    print({k: v for k, v in res.items() if k != "years"})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
