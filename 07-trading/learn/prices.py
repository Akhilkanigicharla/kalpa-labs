"""A630: gets the prices for the learning loop (network step). OANDA 1-minute gold from the Hugging Face dataset
bunqi/OANDA_XAUUSD_Gold (2009 on; older months are kept in the Actions cache, the newest two are asked for again each run)
and COMEX gold futures 5-minute bars from Yahoo for the days after. Prices stay on the machine, never in git.
Usage: python3 -m learn.prices CACHE.parquet [LIVE.csv]"""
from __future__ import annotations

import calendar
import datetime as dt
import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

BASE = "https://huggingface.co/datasets/bunqi/OANDA_XAUUSD_Gold/resolve/main/1/"


def month(y, m):
    last = calendar.monthrange(y, m)[1]; f = f"OANDA_XAUUSD_Gold_1_{y}-{m:02d}-01_to_{y}-{m:02d}-{last:02d}.parquet"
    try:
        d = pd.read_parquet(io.BytesIO(urllib.request.urlopen(BASE + f, timeout=90).read()))
    except Exception:
        return None
    return pd.DataFrame(dict(time_utc=pd.to_datetime(d["time"], unit="s", utc=True), **{k: d[k].astype(float) for k in ("open", "high", "low", "close")}))


def main(argv):
    p = Path(argv[0]); p.parent.mkdir(parents=True, exist_ok=True); today = dt.date.today(); have = pd.read_parquet(p) if p.exists() else None
    todo = [(y, m) for y in range(2009, today.year + 1) for m in range(1, 13) if (y, m) <= (today.year, today.month)]; todo = todo if have is None else todo[-2:]
    new = [x for x in (month(*k) for k in todo) if x is not None]
    if have is None and len(new) < len(todo) - 2:         # a hole in the history would be kept in the cache for ever
        raise SystemExit(f"only {len(new)} of {len(todo)} months could be fetched; nothing saved")
    d = pd.concat([*([have] if have is not None else []), *new]).drop_duplicates("time_utc", keep="last").sort_values("time_utc"); d.to_parquet(p, index=False)
    print("PRICES", len(d), d.time_utc.min(), d.time_utc.max(), "months fetched", len(new))
    if len(argv) < 2:
        return 0
    import yfinance as yf
    g = yf.download("GC=F", period="60d", interval="5m", progress=False, auto_adjust=False); g.columns = [c[0] if isinstance(c, tuple) else c for c in g.columns]; g.to_csv(argv[1]); print("LIVE", len(g), g.index.max()); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
