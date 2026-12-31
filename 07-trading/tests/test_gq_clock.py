"""A585: one clock for the brains. The same UTC moments go through the Python inputs and through the EA's own Core/CClock.mqh,
compiled here with g++ (only MQL5's own time functions are stood in for), for a broker on New York + 7 h and one on European time, in winter, in summer, on the days clocks
change in the US and in Europe, and in the weeks between the two."""
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]; R = ROOT / "research"; MQH = ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Core" / "CClock.mqh"
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "validation"))
pytest.importorskip("numba"); pytest.importorskip("lightgbm")
import gq_inputs as G  # noqa: E402
from winner_anatomy import utc_to_srv  # noqa: E402

# UTC moment -> server hour, weekday (Mon 0) worked out by hand: New York + 7 h
CASES = {"2026-01-14 13:35": (15, 2), "2026-07-15 13:35": (16, 2), "2026-01-14 23:10": (1, 3), "2026-07-15 22:10": (1, 3),
         "2026-03-06 21:30": (23, 4), "2026-03-08 22:30": (1, 0),        # last Friday before and first hour after the US change (8 March)
         "2026-03-18 13:35": (16, 2), "2026-03-30 13:35": (16, 0),       # US already on summer time, Europe not yet; then both
         "2026-10-28 13:35": (16, 2), "2026-10-30 20:30": (23, 4), "2026-11-01 23:30": (1, 0), "2026-11-02 13:35": (15, 0)}
SHIM = """#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <cmath>
#include <cstring>
#include <string>
typedef long datetime; typedef std::string string;
struct MqlDateTime { int year, mon, day, hour, min, sec, day_of_week, day_of_year; };
long NOW_UTC = 0, NOW_BROKER = 0;
datetime TimeGMT() { return NOW_UTC; } datetime TimeTradeServer() { return NOW_BROKER; }
bool TimeToStruct(datetime t, MqlDateTime &s) { time_t x = t; tm g; gmtime_r(&x, &g); s.year = g.tm_year + 1900; s.mon = g.tm_mon + 1; s.day = g.tm_mday;
  s.hour = g.tm_hour; s.min = g.tm_min; s.sec = g.tm_sec; s.day_of_week = g.tm_wday; s.day_of_year = g.tm_yday; return true; }
datetime StructToTime(MqlDateTime &s) { tm g; memset(&g, 0, sizeof g); g.tm_year = s.year - 1900; g.tm_mon = s.mon - 1; g.tm_mday = s.day; g.tm_hour = s.hour; g.tm_min = s.min; g.tm_sec = s.sec; return timegm(&g); }
template <class T> void ZeroMemory(T &x) { memset(&x, 0, sizeof x); }
double MathRound(double x) { return std::round(x); }
enum { TIME_DATE = 1, TIME_MINUTES = 2 }; string TimeToString(datetime, int) { return ""; }
template <class... A> string StringFormat(A...) { return ""; }
#include "%s"
int main(int n, char **a) { for (int i = 1; i + 1 < n; i += 2) { NOW_UTC = atol(a[i]); NOW_BROKER = atol(a[i + 1]); MqlDateTime s; TimeToStruct(CClock::ResearchTime(NOW_BROKER), s);
  printf("%%d %%d\\n", s.hour, (s.day_of_week + 6) %% 7); } }
"""


def test_python_and_ea_read_the_same_hour_and_weekday(tmp_path):
    utc = pd.DatetimeIndex(list(CASES)); srv = utc_to_srv(utc); h, w = G.brain_clock(srv); assert list(zip(h, w)) == list(CASES.values())
    if not shutil.which("g++"):
        pytest.skip("g++ missing: EA side not run")
    (tmp_path / "c.cpp").write_text(SHIM % MQH); subprocess.run(["g++", "-o", str(tmp_path / "c"), str(tmp_path / "c.cpp")], check=True)
    sec = lambda ix: [int(x) for x in (pd.DatetimeIndex(ix) - pd.Timestamp("1970-01-01")).total_seconds()]  # noqa: E731
    europe = utc.tz_localize("UTC").tz_convert("Europe/Athens").tz_localize(None)                          # a broker on European summer time
    for broker in (srv, europe):
        arg = [str(x) for pair in zip(sec(utc), sec(broker)) for x in pair]
        out = subprocess.run([str(tmp_path / "c"), *arg], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
        assert [tuple(map(int, x.split())) for x in out] == list(CASES.values())
