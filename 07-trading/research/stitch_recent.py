"""Build the recent 1-minute gold series for the live replays: broker spot where it has real 1-minute bars, Yahoo GC=F
1-minute bars (gold-today workflow) minus the futures-spot gap elsewhere, and the matching 5-minute file.
The gap is measured per day against the broker's prices, per hour on a contract-roll day (11 Dec 2026: the earlier
single-gap stitch shifted 19-24 Nov by $24 because GC=F rolled to the next contract on 25 Nov).
Usage: python3 research/stitch_recent.py SPOT_M1.parquet GC_F.csv BROKER_5M_SRV.parquet OLD_5M.parquet OUT_M1.parquet OUT_5M_DIR
Research only, not investment advice."""
import sys
from pathlib import Path

import pandas as pd

O = ["open", "high", "low", "close"]


def gaps(y: pd.DataFrame, s: pd.DataFrame) -> pd.Series:
    """Futures minus spot for every Yahoo minute: the day's median; the hour's median on a day where it jumps (roll)."""
    ov = y.merge(s[["time_srv", "close"]], on="time_srv", suffixes=("", "_spot")); d = ov.close - ov.close_spot
    day = ov.time_srv.dt.normalize(); st = d.groupby(day).agg(["median", "std"])
    out = pd.Series(st["median"].reindex(y.time_srv.dt.normalize()).values, index=y.index)
    for roll in st.index[st["std"] > 8]:
        k = day == roll; hr = d[k].groupby(ov.time_srv[k].dt.floor("h")).median(); yk = y.time_srv.dt.normalize() == roll
        out[yk] = hr.reindex(y.time_srv[yk].dt.floor("h")).ffill().bfill().values
    return out.ffill().bfill()


def main(spot, gc, broker5, old5, out1, out5):
    s = pd.read_parquet(spot)[O + ["time_srv"]]
    y = pd.read_csv(gc); t = pd.to_datetime(y[y.columns[0]], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    y = pd.DataFrame(dict(open=y["Open"].values, high=y["High"].values, low=y["Low"].values, close=y["Close"].values, time_srv=t.values)).dropna()
    y = y[~y.time_srv.duplicated()].sort_values("time_srv").reset_index(drop=True)
    g = gaps(y, s)
    for c in O:
        y[c] = y[c].values - g.values
    y0 = y.time_srv.min().normalize(); n = s.groupby(s.time_srv.dt.normalize()).size()
    thin = n.index[(n < 600) & (n.index >= y0)]                         # days where the broker file has 5-minute bars only
    s2 = s[~s.time_srv.dt.normalize().isin(thin)]
    m = pd.concat([s2, y[~y.time_srv.isin(s2.time_srv)]], ignore_index=True).sort_values("time_srv").reset_index(drop=True)
    m["time_srv"] = m.time_srv.astype("datetime64[us]"); m.to_parquet(out1)
    b = pd.read_parquet(broker5); cut = pd.Timestamp("2026-11-19"); f = pd.read_parquet(old5)
    sec = lambda x: ((pd.DatetimeIndex(x) - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1) - 7200).values   # file time = server time - 2 h
    f = f[pd.to_datetime(f.time + 7200, unit="s") < cut]; b = b[b.time_srv >= cut]; end5 = b.time_srv.max()
    r = m[m.time_srv >= end5 + pd.Timedelta(minutes=5)].set_index("time_srv").resample("5min").agg(dict(open="first", high="max", low="min", close="last")).dropna()
    r = r[r.index + pd.Timedelta(minutes=4) <= m.time_srv.max()]                                  # no unfinished bar
    add = pd.concat([b[O].assign(time=sec(b.time_srv), volume=0.0), r[O].assign(time=sec(r.index), volume=0.0)], ignore_index=True)
    Path(out5).mkdir(parents=True, exist_ok=True); pd.concat([f, add[f.columns]], ignore_index=True).to_parquet(Path(out5) / "all.parquet")
    dg = g.groupby(y.time_srv.dt.normalize()).median()
    print(dict(gap_by_day={str(k.date())[5:]: round(float(v), 1) for k, v in dg.items()}, thin_days_replaced=len(thin), m1_end=str(m.time_srv.max()), rows_5m_added=len(add)))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:7]))
