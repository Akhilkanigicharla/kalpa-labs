"""A658 part 3: grounds no test here has used: June 2004 to December 2008, and the same later years on another price source (the public MetaTrader file "XAUUSD 2004 to 2025"). Plan: high-win-why-2027-01-02.md.
Usage: high_win_grounds.py clock XAU_1m_data.jsonl M1_VOL.parquet OUT.parquet. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import fb_run as B  # noqa: E402

say = A.say


def load(path):
    L = []
    with open(path, encoding="utf-8") as f:
        first = f.readline(); say("FIRST LINE", first[:300]); L.append(json.loads(first)); L += [json.loads(x) for x in f if x.strip()]
    d = pd.DataFrame(L)
    if len(d.columns) == 1: c = d.columns[0]; d = d[c].str.split(";", expand=True); d.columns = [x.strip() for x in c.split(";")]
    d.columns = [str(c).strip().lower() for c in d.columns]; k = [c for c in d if "date" in c or "time" in c][0]; t = pd.to_datetime(d[k].astype(str).str.replace(".", "-", regex=False)); m = pd.DataFrame({c: pd.to_numeric(d[c], errors="coerce").values for c in ("open", "high", "low", "close", "volume")}, index=pd.DatetimeIndex(t)).rename(columns=dict(volume="vol")).dropna(); return m[~m.index.duplicated()].sort_index()


def clock(path, price, out):
    """Which clock is it? The hour gold rests, and the shift that fits our own prices best, month by month."""
    m = load(path); say("ROWS", [len(m), str(m.index[0]), str(m.index[-1])]); say("MINUTES A YEAR", {int(y): int(v) for y, v in m.groupby(m.index.year).size().items()}); m.to_parquet(out); o = B.prices(price)
    for y in range(2004, 2026):
        for nm, mo in (("January", 1), ("July", 7)):
            z = m[(m.index.year == y) & (m.index.month == mo)]
            if len(z) < 2000: continue
            h = z.groupby(z.index.hour).size().reindex(range(24), fill_value=0); w = o[(o.index >= z.index[0] - pd.Timedelta("1D")) & (o.index <= z.index[-1] + pd.Timedelta("1D"))]; best = None
            if len(w) > 5000:
                a = np.log(w.close).groupby(w.index.floor("5min")).last().diff(); b = np.log(z.close).groupby(z.index.floor("5min")).last().diff(); c = {s: float(b.corr(a.set_axis(a.index - pd.Timedelta(minutes=s)))) for s in range(-180, 481, 30)}; s = max(c, key=c.get); gap = (z.close - w.close.set_axis(w.index - pd.Timedelta(minutes=s)).reindex(z.index)).dropna(); best = [s, round(c[s], 3), round(float(gap.median()), 3), round(float(gap.abs().quantile(.95)), 3)]
            r = np.log(z.close).diff().abs(); fri = z.index.weekday == 4; q = r[fri].groupby([z.index[fri].hour, z.index[fri].minute]).mean().sort_values(ascending=False).index[:4].tolist(); say(f"CLOCK | {y} {nm} | quietest hours, minutes to add for server time with correlation, middle price gap, 95% of gaps | wildest Friday minutes", [h.sort_values().index[:3].tolist(), best, q])


if __name__ == "__main__":
    dict(clock=clock)[sys.argv[1]](*sys.argv[2:])
