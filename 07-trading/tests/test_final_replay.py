"""A472: the price stitch's futures-spot gap (per day, per hour on a contract-roll day), the all-on preset, and the
replay report (four bots, final chosen by the long tests)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import stitch_recent as S  # noqa: E402


def test_gap_is_per_day_and_per_hour_on_a_roll_day():
    t = pd.date_range("2026-11-24 01:00", "2026-11-26 22:59", freq="1min"); spot = pd.DataFrame(dict(close=3500.0 + np.sin(np.arange(len(t)) / 50.0), time_srv=t))
    gap = np.where(t < pd.Timestamp("2026-11-25 12:00"), 1.0, 26.0)                    # the futures contract rolls at noon on the 25th
    g = S.gaps(pd.DataFrame(dict(close=spot.close.values + gap, time_srv=t)), spot)
    assert np.allclose(g[(t < "2026-11-25").nonzero()[0]], 1.0) and np.allclose(g[(t >= "2026-11-26").nonzero()[0]], 26.0)
    day = (t >= "2026-11-25") & (t < "2026-11-26"); assert np.allclose(g[day.nonzero()[0]], gap[day])   # the roll day follows the hour
    late = pd.DataFrame(dict(close=[3530.0], time_srv=[pd.Timestamp("2026-11-27 05:00")]))               # a day with no spot uses the last gap
    assert S.gaps(pd.concat([pd.DataFrame(dict(close=spot.close.values + gap, time_srv=t)), late], ignore_index=True), spot).iloc[-1] == 26.0


def test_all_on_preset_is_v13_plus_the_news_switch():
    P = ROOT / "ea" / "phase5" / "presets"; keep = lambda s: sorted(l for l in s.splitlines() if l and not l.startswith(";") and not l.startswith("inp_MixMLNews"))
    for sz in ("10K", "100K"):
        a = (P / f"Demo_v15_All_{sz}.set").read_text(); b = (P / f"Demo_v13_FTMO2Step_{sz}.set").read_text()
        assert keep(a) == keep(b) and "inp_MixMLNews=true" in a and "inp_W_FriendSMC=1.0" in a and "inp_MixMLGate=true" in a and "DEMO ONLY" in a


def test_replay_report_and_rule():
    r = json.loads((ROOT / "reports" / "final-bot-replay-2026-12-11.json").read_text()); assert list(r["bots"]) == ["v1.2", "v1.3", "v1.4", "All"]
    for b in r["bots"].values():
        k = b["k100"]; assert k["wins"] + k["losses"] + k["open"] == k["trades"] > 30 and abs(b["nov_1_29_usd"] + b["nov30_on_usd"] - k["usd"]) <= 2
    doc = (ROOT / "research" / "validation" / "final-bot-replay-2026-12-11.md").read_text()
    assert "How the best is chosen: not from this replay." in doc and "**final = v1.2**" in doc
    for n in ("v12", "v13", "v14", "All"):
        assert (ROOT / "research" / "validation" / f"final-bot-replay-{n}-2026-12-11.csv").exists()
