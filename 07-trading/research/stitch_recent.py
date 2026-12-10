"""Extend the stitched spot 1-minute history with Yahoo GC=F 1-minute bars (gold-today workflow), shifted by the measured
futures-spot gap, and extend the 5-minute file the same way. Used by the live replays.
Usage: python3 research/stitch_recent.py SPOT_M1.parquet GC_F.csv OLD_5M.parquet OUT_M1.parquet OUT_5M_DIR [BASE_M1.parquet]
Research only, not investment advice."""
import sys
from pathlib import Path

import pandas as pd


def main(spot, gc, old5, out1, out5, base=None):
    """spot = broker spot history (measures the gap); base = file to fill (default spot), e.g. an earlier stitched file."""
    s = pd.read_parquet(spot)[["open", "high", "low", "close", "time_srv"]]; b0 = pd.read_parquet(base)[list(s.columns)] if base else s
    y = pd.read_csv(gc); t = pd.to_datetime(y["Datetime"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    y = pd.DataFrame(dict(open=y["Open"].values, high=y["High"].values, low=y["Low"].values, close=y["Close"].values, time_srv=t.values)).dropna()
    y = y[~y.time_srv.duplicated()].sort_values("time_srv").reset_index(drop=True)
    ov = y.merge(s[["time_srv", "close"]], on="time_srv", suffixes=("", "_spot"))
    if len(ov) < 500:
        print("too little overlap to measure the futures-spot gap:", len(ov)); return 1
    dg = (ov.close - ov.close_spot).groupby(ov.time_srv.dt.normalize()).median()                    # the gap drifts, so one value per day
    gap = dg.reindex(pd.DatetimeIndex(sorted(set(y.time_srv.dt.normalize())))).ffill().bfill()
    new = y[~y.time_srv.isin(b0.time_srv)].copy(); g = gap.reindex(new.time_srv.dt.normalize()).values
    for c in ("open", "high", "low", "close"):
        new[c] = new[c].values - g
    m = pd.concat([b0, new], ignore_index=True).sort_values("time_srv").reset_index(drop=True); m["time_srv"] = m.time_srv.astype("datetime64[us]"); m.to_parquet(out1)
    end = b0.time_srv.max(); new = new[new.time_srv > end]
    f = pd.read_parquet(old5); last5 = pd.to_datetime(int(f.time.max()) + 7200, unit="s")          # file time = server time - 2 h, in seconds
    n = new[new.time_srv >= last5 + pd.Timedelta(minutes=5)].set_index("time_srv").resample("5min").agg(dict(open="first", high="max", low="min", close="last")).dropna()
    n = n.iloc[:-1] if len(n) and n.index[-1] + pd.Timedelta(minutes=5) > new.time_srv.max() + pd.Timedelta(minutes=1) else n   # drop an unfinished bar
    add = n.reset_index(drop=True).assign(time=((n.index - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1) - 7200).values, volume=int(f.volume.tail(500).median()))
    Path(out5).mkdir(parents=True, exist_ok=True); pd.concat([f, add[f.columns]], ignore_index=True).to_parquet(Path(out5) / "all.parquet")
    print(dict(gap_first=round(float(gap.iloc[0]), 2), gap_last=round(float(gap.iloc[-1]), 2), overlap=len(ov), base_end=str(end), added_m1=len(m) - len(b0), m1_end=str(m.time_srv.max()), new_5m=len(add)))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:7]))
