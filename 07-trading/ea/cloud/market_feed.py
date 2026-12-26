#!/usr/bin/env python3
"""A593: the slow market numbers of the final gold brain, one line for the EA (MQL5/Files/kalpa_market.csv).
Row: made_utc,vix,vix_chg,us10_chg,real,real_chg,cot_net,cot_chg,tone      (nan = not known; the brain then does without it)
- VIX, 10-year yield and 10-year real yield: FRED, one business day late, changes over 5 values. This product uses the FRED
  API or data but is not endorsed or certified by the Federal Reserve Bank of St. Louis.
- Gold positions of managed money: CFTC public reporting, weekly, for Tuesday, out on Friday; (long - short) / open interest.
- News tone: the last finished UTC day in kalpa_news_tone.csv (GDELT Project), written by news_tone.py on the same server.
Same definitions and release times as the training (research/gq_inputs.py macro_frame, cot_frame, news_frame). Standard library
only, a few MB of memory, no key, no login, read-only. Usage: market_feed.py OUT.csv NEWS_TONE.csv     Not investment advice."""
import csv
import datetime as dt
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}&cosd={}"
CFTC = "https://publicreporting.cftc.gov/resource/72hh-3qpy.json?"
NAN = float("nan")


def get(url: str, tries: int = 4) -> str:
    err = ""
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "gold-market-feed/1.0"}), timeout=60) as r:
                return r.read(4_000_000).decode("utf-8-sig", "replace")
        except Exception as x:  # network, timeout, HTTP error
            err = repr(x)[:120]; time.sleep(10 * (k + 1))
    print("skip", url.split("?")[0], err, file=sys.stderr); return ""


def ready(day: dt.date) -> dt.datetime:
    """When a FRED daily value can be used: two midnights (New York + 7 h) after its business day, in UTC, as in training."""
    d = day + dt.timedelta(days=1)
    while d.weekday() > 4:
        d += dt.timedelta(days=1)
    return dt.datetime.combine(d + dt.timedelta(days=1), dt.time()) - dt.timedelta(hours=2)


def fred(text: str, now: dt.datetime):
    """CSV text -> (last value, change over 5 values) among the values that were out by `now`."""
    v = []
    for row in csv.reader(io.StringIO(text)):
        try:
            d = dt.date.fromisoformat(row[0]); x = float(row[1])
        except (ValueError, IndexError):
            continue
        if ready(d) <= now:
            v.append(x)
    return (v[-1], v[-1] - v[-6]) if len(v) >= 6 else (v[-1] if v else NAN, NAN)


def cot(text: str, now: dt.datetime):
    """CFTC rows -> (net share of open interest, change over 4 reports); a Tuesday report counts from that Saturday 00:00."""
    out = {}
    for r in json.loads(text or "[]"):
        try:
            d = dt.date.fromisoformat(r["report_date_as_yyyy_mm_dd"][:10])
            net = (float(r["m_money_positions_long_all"]) - float(r["m_money_positions_short_all"])) / float(r["open_interest_all"])
        except (KeyError, ValueError, ZeroDivisionError):
            continue
        sat = d + dt.timedelta(days=(5 - d.weekday()) % 7)
        if dt.datetime.combine(sat, dt.time()) - dt.timedelta(hours=2) <= now:
            out[d] = net
    v = [out[k] for k in sorted(out)]
    return (v[-1], v[-1] - v[-5]) if len(v) >= 5 else (v[-1] if v else NAN, NAN)


def tone(path: str, now: dt.datetime) -> float:
    """Tone of the last UTC day that was finished and 4 hours old (6:00 server time the next day, as in training)."""
    best = ("", NAN)
    try:
        for row in csv.reader(open(path, encoding="utf-8", errors="replace")):
            try:
                d = dt.datetime.strptime(row[0], "%Y.%m.%d"); x = float(row[1])
            except (ValueError, IndexError):
                continue
            if d + dt.timedelta(hours=28) <= now and row[0] > best[0] and now - d < dt.timedelta(days=5):
                best = (row[0], x)
    except OSError as x:
        print("skip news tone", x, file=sys.stderr)
    return best[1]


def line(now: dt.datetime, news_path: str) -> str:
    since = (now - dt.timedelta(days=45)).date().isoformat()
    vix, us10, real = (fred(get(FRED.format(s, since)), now) for s in ("VIXCLS", "DGS10", "DFII10"))
    q = urllib.parse.urlencode({"$select": "report_date_as_yyyy_mm_dd,open_interest_all,m_money_positions_long_all,m_money_positions_short_all",
                                "$where": "cftc_contract_market_code='088691'", "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": "10"})
    net = cot(get(CFTC + q), now); v = [vix[0], vix[1], us10[1], real[0], real[1], net[0], net[1], tone(news_path, now)]
    return now.strftime("%Y.%m.%d %H:%M") + "," + ",".join(f"{x:.6g}" for x in v)


if __name__ == "__main__":
    row = line(dt.datetime.now(dt.timezone.utc).replace(tzinfo=None), sys.argv[2]); print(row)
    if row.count("nan") == 8:
        sys.exit("nothing could be read: the old file stays")
    tmp = sys.argv[1] + ".tmp"
    with open(tmp, "w", encoding="ascii") as f:
        f.write(row + "\n")
    os.replace(tmp, sys.argv[1])
