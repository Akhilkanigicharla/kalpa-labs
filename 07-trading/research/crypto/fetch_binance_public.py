"""Download free public Binance history (data.binance.vision, no account, no key) for the crypto bot backtest.
Writes compact gzip CSVs into ./out. Read-only public market data."""
import csv, gzip, io, os, re, sys, time, zipfile, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from statistics import median

S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
BASE = "https://data.binance.vision/"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"

def get(url, tries=4):
    url = urllib.parse.quote(url, safe=":/?&=%")  # a few symbols have non-ASCII names
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):  # the file does not exist: do not retry
                raise
            err = e
        except Exception as e:  # noqa
            err = e
    raise err

def s3_list(prefix, delimiter="/"):
    """Return (common prefixes, keys) under a prefix, following pagination."""
    prefixes, keys, marker = [], [], ""
    while True:
        url = f"{S3}?delimiter={delimiter}&prefix={prefix}" + (f"&marker={marker}" if marker else "")
        root = ET.fromstring(get(url))
        prefixes += [e.find(NS + "Prefix").text for e in root.findall(NS + "CommonPrefixes")]
        ks = [e.find(NS + "Key").text for e in root.findall(NS + "Contents")]
        keys += ks
        if root.find(NS + "IsTruncated").text != "true":
            return prefixes, keys
        nm = root.find(NS + "NextMarker")
        marker = nm.text if nm is not None else (ks[-1] if ks else prefixes[-1])

def rows_from_zip(key):
    z = zipfile.ZipFile(io.BytesIO(get(BASE + key)))
    out = []
    for name in z.namelist():
        for row in csv.reader(io.TextIOWrapper(z.open(name), "utf-8")):
            if row and row[0].replace(".", "").isdigit():
                out.append(row)
    return out

def ts_to_dt(ts):
    ts = int(float(ts))
    while ts > 10**11:  # ms or us to seconds
        ts //= 1000
    return datetime.fromtimestamp(ts, timezone.utc)

STABLE = {"USDC","BUSD","TUSD","USDP","PAX","DAI","FDUSD","UST","USTC","SUSD","EUR","GBP","AUD","EURI","AEUR","USD1","XUSD","BFUSD","USDE","PYUSD","RLUSD","USDS","USDSB","BKRW","IDRT","BIDR","BVND","NGN","RUB","TRY","UAH","BRL","ZAR","PLN","RON","ARS","MXN","COP","CZK","JPY","VAI","USDD","FRAX","LUSD","GUSD","USTC","EURC","USDT","U","USDF","USDX"}
WRAPPED = {"WBTC","WBETH","BETH","WETH","PAXG","XAUT","BTCB","WBNB","STETH","WSTETH","BNSOL"}

def keep_symbol(sym, allsyms):
    if not sym.endswith("USDT"): return False
    b = sym[:-4]
    if b in STABLE or b in WRAPPED: return False
    if b.endswith("DOWN") or b.endswith("BULL") or b.endswith("BEAR"): return False
    if b.endswith("UP") and (b[:-2] + "DOWNUSDT") in allsyms: return False
    return True

def fetch_symbol_daily(sym, market="spot"):
    try:
        return _fetch_symbol_daily(sym, market)
    except Exception as e:
        print("skip symbol", ascii(sym), e, file=sys.stderr)
        return sym, []

def _fetch_symbol_daily(sym, market="spot"):
    root = "data/spot/monthly/klines" if market == "spot" else "data/futures/um/monthly/klines"
    _, keys = s3_list(f"{root}/{sym}/1d/")
    keys = sorted(k for k in keys if k.endswith(".zip"))
    rows = []
    for k in keys:
        try: rows += rows_from_zip(k)
        except Exception as e: print("skip", k, e, file=sys.stderr)
    return sym, rows

def daily_tail(sym, market, last_date, end_date):
    """Daily files for the days after the last monthly file."""
    root = "data/spot/daily/klines" if market == "spot" else "data/futures/um/daily/klines"
    rows, d = [], last_date + timedelta(days=1)
    if (end_date - last_date).days > 45:  # delisted long ago: nothing newer exists
        return rows
    while d <= end_date:
        try: rows += rows_from_zip(f"{root}/{sym}/1d/{sym}-1d-{d:%Y-%m-%d}.zip")
        except Exception: pass
        d += timedelta(days=1)
    return rows

T0 = time.time()

def main():
    os.makedirs("out", exist_ok=True)
    end_date = (datetime.now(timezone.utc) - timedelta(days=1)).date()
    prefixes, _ = s3_list("data/spot/monthly/klines/")
    allsyms = {p.rstrip("/").split("/")[-1] for p in prefixes}
    syms = sorted(s for s in allsyms if keep_symbol(s, allsyms))
    print("spot USDT symbols ever listed (after filters):", len(syms), "of", len(allsyms), flush=True)
    data = {}
    with ThreadPoolExecutor(32) as ex:
        for sym, rows in ex.map(fetch_symbol_daily, syms):
            if rows:
                d = {}
                for r in rows:
                    d[ts_to_dt(r[0]).date()] = (float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7]))
                data[sym] = d
    print("symbols with data:", len(data), "seconds", round(time.time() - T0), flush=True)
    # monthly rank by median 30-day quote volume; keep symbols ever in the top 25 (bias-free on Binance listings)
    first = {s: min(d) for s, d in data.items()}
    keepers, ranks = set(), []
    m = datetime(2018, 8, 1).date()
    while m <= end_date:
        scored = []
        for s, d in data.items():
            if (m - first[s]).days < 365: continue
            vols = [d[m - timedelta(days=i)][4] for i in range(1, 31) if (m - timedelta(days=i)) in d]
            if len(vols) >= 25:
                scored.append((median(vols), s))
        scored.sort(reverse=True)
        top = [(s, v) for v, s in scored[:25] if v >= 2_000_000]
        for i, (s, v) in enumerate(top):
            ranks.append((m.isoformat(), i + 1, s, round(v)))
            keepers.add(s)
        m = (m.replace(day=28) + timedelta(days=5)).replace(day=1)
    keepers |= {"BTCUSDT", "ETHUSDT"}
    print("symbols ever in monthly top 25:", len(keepers), "seconds", round(time.time() - T0), flush=True)
    # add the days after the last monthly file for keepers
    def tail(s):
        return s, daily_tail(s, "spot", max(data[s]), end_date)
    with ThreadPoolExecutor(16) as ex:
        for s, rows in ex.map(tail, sorted(keepers)):
            for r in rows:
                data[s][ts_to_dt(r[0]).date()] = (float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[7]))
    with gzip.open("out/spot_daily.csv.gz", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["symbol", "date", "open", "high", "low", "close", "quote_volume"])
        for s in sorted(keepers):
            for d in sorted(data[s]):
                o, h, l, c, v = data[s][d]
                w.writerow([s, d.isoformat(), f"{o:.8g}", f"{h:.8g}", f"{l:.8g}", f"{c:.8g}", round(v)])
    with gzip.open("out/monthly_rank.csv.gz", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["month", "rank", "symbol", "median_quote_volume_30d"]); w.writerows(ranks)
    with open("out/listing_dates.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["symbol", "first_day", "last_day", "days"])
        for s in sorted(data): w.writerow([s, min(data[s]), max(data[s]), len(data[s])])
    # perpetual futures: daily prices and funding for BTC and ETH
    for sym in ("BTCUSDT", "ETHUSDT"):
        _, rows = fetch_symbol_daily(sym, "futures")
        d = {ts_to_dt(r[0]).date(): (float(r[1]), float(r[4])) for r in rows}
        for r in daily_tail(sym, "futures", max(d), end_date):
            d[ts_to_dt(r[0]).date()] = (float(r[1]), float(r[4]))
        with gzip.open(f"out/perp_daily_{sym}.csv.gz", "wt", newline="") as f:
            w = csv.writer(f); w.writerow(["date", "open", "close"])
            for k in sorted(d): w.writerow([k.isoformat(), d[k][0], d[k][1]])
        _, keys = s3_list(f"data/futures/um/monthly/fundingRate/{sym}/")
        fr = []
        for k in sorted(x for x in keys if x.endswith(".zip")):
            for r in rows_from_zip(k):
                fr.append((ts_to_dt(r[0]).strftime("%Y-%m-%dT%H:%M"), r[1], r[2]))
        with gzip.open(f"out/funding_{sym}.csv.gz", "wt", newline="") as f:
            w = csv.writer(f); w.writerow(["time_utc", "interval_hours", "funding_rate"]); w.writerows(fr)
        print(sym, "perp days", len(d), "funding rows", len(fr), "first", fr[0][0] if fr else None, "last", fr[-1][0] if fr else None)
    # BTC hourly opens at 21:00 and 23:00 UTC (time-of-day test)
    _, keys = s3_list("data/spot/monthly/klines/BTCUSDT/1h/")
    hrs = []
    def hz(k):
        return [(ts_to_dt(r[0]), float(r[1])) for r in rows_from_zip(k)]
    with ThreadPoolExecutor(16) as ex:
        for rows in ex.map(hz, sorted(x for x in keys if x.endswith(".zip"))):
            hrs += [(t.strftime("%Y-%m-%dT%H"), o) for t, o in rows if t.hour in (21, 23)]
    with gzip.open("out/btc_hourly_21_23.csv.gz", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["hour_utc", "open"]); w.writerows(sorted(hrs))
    print("hourly rows", len(hrs))
    print("spot last day", max(data["BTCUSDT"]), "first", min(data["BTCUSDT"]))

if __name__ == "__main__":
    main()
