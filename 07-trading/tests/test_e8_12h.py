"""A400: the 12h strategy on E8 challenges: risk and time-limit parameters, the 60-day inactivity rule, the committed table."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import e8_12h as H  # noqa: E402
import e8_account as E  # noqa: E402

DAY = 86400


def test_risk_size_changes_lots_and_the_skip_line():
    assert E.lots(10_000, 74.0, 0.30) == 0 and E.lots(10_000, 74.0, 0.50) == 1 and E.lots(10_000, 24.8, 1.00) == 4
    assert H.RISKS == (0.30, 0.50, 1.00) and H.SETTINGS == ("2.0R", "1.0R") and H.IDLE == 60


def test_sixty_days_without_a_closed_trade_ends_the_challenge():
    t_in = np.array([10, 15, 90, 95], dtype="int64") * DAY; t_out = t_in + 3600; d = np.full(4, 4.8); u = np.full(4, 1.0)
    assert E.replay(t_in, t_out, d, u, 10 * DAY, 0.30, 36500, 60)["outcome"] == "idle"          # 75-day gap
    assert E.replay(t_in, t_out, d, u, 10 * DAY, 0.30, 36500)["outcome"] == "open"               # rule off: nothing happens
    t2 = np.array([10, 60, 110, 160], dtype="int64") * DAY
    assert E.replay(t2, t2 + 3600, d, u, 10 * DAY, 0.30, 36500, 60)["outcome"] == "open"        # a trade every 50 days is fine


def test_no_limit_lets_a_slow_winner_pass_that_twelve_months_leaves_open():
    n = 300; t_in = (10 + 5 * np.arange(n, dtype="int64")) * DAY; d = np.full(n, 4.8); u = np.full(n, 1.0)       # +$6 every 5 days
    assert E.replay(t_in, t_in + 3600, d, u, 10 * DAY, 0.30, 365)["outcome"] == "open"
    assert E.replay(t_in, t_in + 3600, d, u, 10 * DAY, 0.30, 36500)["outcome"] == "pass"


def test_committed_table_has_six_runs_and_no_run_passes_every_challenge():
    c = pd.read_csv(H.CSV); g = c.groupby("run").outcome.value_counts().unstack(fill_value=0)
    assert len(g) == 6 and set(c.outcome) <= {"pass", "fail", "idle", "open"} and (g["pass"] < c.groupby("run").size()).all()
    best = g.loc["2.0R target, 0.50% risk"]
    assert (int(best["pass"]), int(best["fail"]), int(best["idle"])) == (222, 2, 15)
    assert c[(c.run == "2.0R target, 0.50% risk") & (c.outcome == "pass")].days.median() > 365 * 2
