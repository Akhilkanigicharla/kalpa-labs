"""A590 (25 Dec 2026), Akhil: "Fix the time in all the brains". The exit brain, lot sizer, ML gate and brain-all read
their hour and weekday on the research clock (New York + 7 h), which the models were trained on (the trade list's
hour 0 is the daily break). This mirrors Core/CClock.mqh line by line and checks it against the IANA New York zone
for every hour from 2016 to 2030, then checks the hour and weekday the brains get in winter and summer, for a broker on
New York + 7 and for one on European summer time (the weeks where the two differ)."""
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SRC = Path(__file__).resolve().parents[1] / "ea" / "phase5" / "EA_XAUUSD"
CLOCK = (SRC / "Core" / "CClock.mqh").read_text()
NY = ZoneInfo("America/New_York")


def nth_sunday(year, mon, nth):                       # CClock::NthSunday
    d = datetime(year, mon, 1); dow = (d.weekday() + 1) % 7          # MQL day_of_week: Sunday = 0
    return d + timedelta(days=(7 - dow) % 7 + 7 * (nth - 1))


def ny_plus7(utc):                                    # CClock::NyPlus7
    on = nth_sunday(utc.year, 3, 2) + timedelta(hours=7); off = nth_sunday(utc.year, 11, 1) + timedelta(hours=6)
    return 3 if on <= utc < off else 2


def research_time(broker_t, broker_offset_h):         # CClock::ResearchTime
    utc = broker_t - timedelta(hours=broker_offset_h)
    return utc + timedelta(hours=ny_plus7(utc))


def test_mirror_matches_the_mql_source():
    assert "int first = 1 + (7 - w.day_of_week) % 7;" in CLOCK
    assert "NthSunday(u.year, 3, 2) + 7 * 3600" in CLOCK and "NthSunday(u.year, 11, 1) + 6 * 3600" in CLOCK
    assert "return (utc >= on && utc < off) ? 3 : 2;" in CLOCK


def test_ny_plus7_matches_new_york_every_hour_2016_2030():
    t = datetime(2016, 1, 1); end = datetime(2031, 1, 1); bad = 0
    while t < end:
        real = (t.replace(tzinfo=timezone.utc).astimezone(NY).utcoffset().total_seconds() / 3600) + 7
        bad += int(real != ny_plus7(t)); t += timedelta(hours=1)
    assert bad == 0


def _eu_offset(utc):                                  # a broker on Europe/Athens-style time (EET/EEST)
    return utc.replace(tzinfo=timezone.utc).astimezone(ZoneInfo("Europe/Athens")).utcoffset().total_seconds() / 3600


def test_brain_hour_and_weekday_winter_and_summer():
    cases = [datetime(2026, 1, 14, 15, 30), datetime(2026, 7, 15, 15, 30),          # winter, summer: both clocks agree
             datetime(2026, 3, 18, 15, 30), datetime(2026, 10, 28, 15, 30),          # US/EU summer time apart
             datetime(2026, 3, 9, 0, 30), datetime(2026, 11, 1, 23, 30)]             # around midnight: weekday must hold
    for utc in cases:
        want = utc + timedelta(hours=ny_plus7(utc))   # the research clock the models were trained on
        for off in (ny_plus7(utc), _eu_offset(utc)):  # broker on New York + 7, broker on European time
            broker = utc + timedelta(hours=off)
            got = research_time(broker, off)
            assert (got.hour, got.weekday()) == (want.hour, want.weekday()), (utc, off)
    # the old EA fed the UTC hour: 2 or 3 hours off the training clock all year
    assert all((utc + timedelta(hours=ny_plus7(utc))).hour != utc.hour for utc in cases)


def test_every_brain_uses_the_research_clock():
    ex = (SRC / "Execution" / "CExitBrain.mqh").read_text(); mix = (SRC / "Execution" / "CMixEngine.mqh").read_text()
    ba = (SRC / "Execution" / "CBrainAll.mqh").read_text(); ea = (SRC / "EA_XAUUSD.mq5").read_text()
    assert "TimeToStruct(CClock::ResearchTime(t_open), u);" in ex and "TimeGMT()" not in ex.split("static bool Features(", 1)[1][:900]
    assert "MqlDateTime mt; TimeToStruct(CClock::ResearchTime(ti), mt);" in mix
    assert "TimeToStruct(CClock::ResearchTime(ti), t);" in ba
    assert 'Logger.Info("INIT", CClock::Line());' in ea and re.search(r"IST %s", CLOCK)
