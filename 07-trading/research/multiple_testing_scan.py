"""Multiple-testing screen over every trade list in research/validation (T0049, 18 Dec 2026).

Why: the lab has tried dozens of setups on the same gold history. With that many tries,
some look good by luck (the 'multiple testing bias' card in the 18 Dec reel). This asks
each (trade list, setup) whether mean R > 0 (one-sided t-test), then corrects the p-values
with Benjamini-Hochberg (share of lucky winners <= 5%) and Bonferroni (no lucky winner).

Caveats: trades are treated as independent. A trade series saved in several files counts
once (also_in). Variants of one setup still overlap, so the tests are not independent;
BH stays valid under positive dependence (Benjamini & Yekutieli 2001). R values are as recorded in each file.
Research only. Not investment advice. Run: python3 research/multiple_testing_scan.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.metrics import bh_adjust, bonferroni_adjust, sortino  # noqa: E402

VAL = Path(__file__).resolve().parent / "validation"
SKIP = ("last-week", "today-trades", "week-trades", "trend-reset")  # live samples / not gold R
MIN_TRADES = 30


def rows() -> list[dict]:
    out, seen = [], {}
    for f in sorted(VAL.glob("*trades*.csv")):
        if f.name.startswith(SKIP):
            continue
        d = pd.read_csv(f)
        if "r" not in d.columns:
            continue
        key = "strategy" if "strategy" in d.columns else ("setting" if "setting" in d.columns else None)
        groups = d.groupby(key) if key else [("(all)", d)]
        for name, g in groups:
            r = pd.to_numeric(g["r"], errors="coerce").dropna().to_numpy()
            if len(r) < MIN_TRADES:
                continue
            sig = hash(np.round(r, 4).tobytes())
            if sig in seen:  # the same trade series saved in another file: one test, not two
                seen[sig]["also_in"] += 1
                continue
            t = stats.ttest_1samp(r, 0.0, alternative="greater")
            row = {"also_in": 0, "file": f.name, "setup": str(name), "trades": len(r),
                   "mean_r": r.mean(), "win": (r > 0).mean(), "t": float(t.statistic),
                   "p": float(t.pvalue), "sortino_trade": sortino(r, periods=1)}
            seen[sig] = row
            out.append(row)
    return out


def main() -> pd.DataFrame:
    df = pd.DataFrame(rows())
    df["bh_q"] = bh_adjust(df["p"].to_numpy())
    df["bonf"] = bonferroni_adjust(df["p"].to_numpy())
    df = df.sort_values("p").reset_index(drop=True)
    return df


if __name__ == "__main__":
    res = main()
    pd.set_option("display.width", 200)
    print(f"{len(res)} (list, setup) tests; raw p<=0.05: {(res.p <= 0.05).sum()}; "
          f"BH q<=0.05: {(res.bh_q <= 0.05).sum()}; Bonferroni<=0.05: {(res.bonf <= 0.05).sum()}")
    print(res.round(4).to_string())
