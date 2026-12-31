"""Download public OANDA XAU_USD 1-minute bars 2015-2026 (Hugging Face dataset bunqi/OANDA_XAUUSD_Gold) to
/tmp/oanda_m1.parquet and /tmp/oanda_m1_vol.parquet (with tick volume). Same code as the exits-v21 replay workflow."""
import calendar, io, urllib.request, pandas as pd
base = "https://huggingface.co/datasets/bunqi/OANDA_XAUUSD_Gold/resolve/main/1/"
parts = []
for y in range(2015, 2027):
    for mth in range(1, 13):
        last = calendar.monthrange(y, mth)[1]
        f = f"OANDA_XAUUSD_Gold_1_{y}-{mth:02d}-01_to_{y}-{mth:02d}-{last:02d}.parquet"
        try:
            d = pd.read_parquet(io.BytesIO(urllib.request.urlopen(base + f, timeout=60).read()))
            parts.append(d)
        except Exception as x:
            print("missing", f, x)
d = pd.concat(parts)
t = pd.to_datetime(d["time"], unit="s", utc=True)
out = pd.DataFrame(dict(time_utc=t, open=d.open.astype(float), high=d.high.astype(float), low=d.low.astype(float), close=d.close.astype(float)))
out = out.drop_duplicates("time_utc").sort_values("time_utc")
out.to_parquet("/tmp/oanda_m1.parquet", index=False); print(len(out), out.time_utc.min(), out.time_utc.max())
vc = [c for c in d.columns if "vol" in c.lower()]; print("columns", list(d.columns))
out2 = out.copy(); out2["vol"] = (d.set_index(t)[vc[0]].astype(float).groupby(level=0).first().reindex(out.time_utc).values if vc else 1.0)
out2.to_parquet("/tmp/oanda_m1_vol.parquet", index=False)
