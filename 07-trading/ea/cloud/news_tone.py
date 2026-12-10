#!/usr/bin/env python3
"""A471: daily gold-news tone from the GDELT DOC 2.0 API (free, no key, no login).
Data credit: The GDELT Project, https://www.gdeltproject.org/ (free for any use with this credit).
The same code builds the history (GitHub Actions) and the live file on the bot's server (cron), so the ML sees the
same numbers in tests and live. Standard library only. Read-only: it never sends anything except the search query.
Usage: news_tone.py OUT.csv [START_YYYYMMDD]     (no start = last 45 days)
Output rows: day (UTC, YYYY.MM.DD), tone (article-weighted mean), vol (matching articles). Not investment advice."""
import csv
import datetime as dt
import io
import os
import re
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.gdeltproject.org/api/v2/doc/doc"
QUERY = '("gold price" OR "gold prices" OR bullion) sourcelang:english'
CHUNK_DAYS, PAUSE, TRIES, TIMEOUT = 365, 8, 6, 60   # GDELT asks for at most one request per 5 s and answers 429 when busy


def fetch(mode: str, a: dt.datetime, b: dt.datetime) -> str:
    q = urllib.parse.urlencode(dict(query=QUERY, mode=mode, format="csv", startdatetime=a.strftime("%Y%m%d%H%M%S"),
                                    enddatetime=b.strftime("%Y%m%d%H%M%S")))
    for k in range(TRIES):
        try:
            req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "kalpa-news-tone/1.0"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                txt = r.read(4_000_000).decode("utf-8-sig", "replace")
            if re.search(r"\d{4}", txt.split("\n", 2)[1] if "\n" in txt else ""):
                return txt
            err = txt[:120].replace("\n", " ")
        except Exception as x:  # network, timeout, HTTP 429
            err = repr(x)[:120]
        time.sleep(30 * (k + 1))                                       # back off: 30 s, 60 s, ... (429 = too many requests)
    print("skip", mode, a.date(), err, file=sys.stderr)
    return ""


def bins(txt: str, want: str = "") -> dict:
    """CSV text (Date, Series, Value) -> {(YYYYMMDD, raw time text): value}; keeps one series."""
    out, keep = {}, None
    for row in csv.reader(io.StringIO(txt)):
        if len(row) < 2:
            continue
        d = re.sub(r"\D", "", row[0])
        if len(d) < 8:
            continue
        name = row[1] if len(row) > 2 else ""
        if keep is None and (not want or want in name.lower()):
            keep = name
        if name != keep:
            continue
        try:
            out[(d[:8], row[0])] = float(row[-1])
        except ValueError:
            pass
    return out


def daily(tone: dict, vol: dict) -> dict:
    """Article-weighted mean tone per UTC day. Days with no matching article are left out."""
    acc = {}
    for key, v in vol.items():
        if v > 0 and key in tone:
            s = acc.setdefault(key[0], [0.0, 0.0]); s[0] += tone[key] * v; s[1] += v
    return {d: (s[0] / s[1], s[1]) for d, s in acc.items()}


def load(path: str) -> dict:
    old = {}
    if os.path.exists(path):
        with open(path, newline="") as f:
            for row in csv.reader(f):
                if len(row) == 3 and re.fullmatch(r"\d{4}\.\d\d\.\d\d", row[0]):
                    try:
                        old[row[0].replace(".", "")] = (float(row[1]), float(row[2]))
                    except ValueError:
                        pass
    return old


def main(argv) -> int:
    if len(argv) < 2 or (len(argv) > 2 and not re.fullmatch(r"20\d{6}", argv[2])):
        print(__doc__); return 2
    out = argv[1]; now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    end = dt.datetime(now.year, now.month, now.day) + dt.timedelta(days=1)
    a = dt.datetime.strptime(argv[2], "%Y%m%d") if len(argv) > 2 else end - dt.timedelta(days=45)
    rows, got = load(out), 0
    while a < end:
        b = min(a + dt.timedelta(days=CHUNK_DAYS), end)
        t = fetch("timelinetone", a, b); time.sleep(PAUSE); v = fetch("timelinevolraw", a, b); time.sleep(PAUSE)
        d = daily(bins(t), bins(v, "count") or bins(v)); rows.update(d); got += len(d)
        print(a.date(), b.date(), "days", len(d), "bins", len(bins(t)), flush=True)
        if d:
            save(out, rows)                                             # after every chunk, so a stopped run keeps what it has
        a = b
    if not got:
        print("no data fetched; file left as it was", file=sys.stderr); return 1
    print("wrote", out, len(rows), "days"); return 0


def save(out: str, rows: dict) -> None:
    tmp = out + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["day", "tone", "vol"])
        for d in sorted(rows):
            w.writerow([f"{d[:4]}.{d[4:6]}.{d[6:8]}", f"{rows[d][0]:.4f}", f"{rows[d][1]:.0f}"])
    os.replace(tmp, out)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
