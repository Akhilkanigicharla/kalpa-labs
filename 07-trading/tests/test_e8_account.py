"""A399: the E8 challenge replay (sizing, day rules, pass/fail lines) and the E8 preset for the brain."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import e8_account as E  # noqa: E402

PRESETS = ROOT / "ea" / "phase5" / "presets"
DAY = 86400


def _kv(name):
    return dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))


def _run(pnls, gap=3600, dist=4.8, hold=600):
    n = len(pnls); t_in = np.arange(n, dtype="int64") * gap + 10 * DAY
    return E.replay(t_in, t_in + hold, np.full(n, dist), np.array(pnls, float), 10 * DAY)


def test_lots_follow_the_ea_rule():
    assert E.lots(10_000, 4.8) == 6                      # $30 budget / ($4.80 + $0.20) = 6 x 0.01 lot
    assert E.lots(10_000, 0.8) == 10                     # capped at 0.10 lot
    assert E.lots(10_000, 40.0) == 1                     # budget buys 0 lots, 0.01 risks $40.20 <= 1.5 x $30
    assert E.lots(10_000, 45.0) == 0                     # $45.20 > $45: skipped
    assert E.RISK_PCT == 0.30 and E.FLOOR == 9_200 and E.TARGET == 10_800 and E.FIRM_DAY_LOSS_PCT == 2.5


def test_winning_list_passes_and_losing_list_fails_on_the_loss_line():
    win = _run([1.4] * 400)                              # 6 lots x $1.40 = +$8.40 a trade; the 2% day cap spreads it over days
    assert win["outcome"] == "pass" and win["balance"] >= 10_800
    lose = _run([-4.8] * 400)                            # about -$29 a trade; the EA's $150 day stop limits each day
    assert lose["outcome"] == "fail" and 9_000 < lose["balance"] <= 9_200 and lose["days"] > 4      # needs 6+ days at $150 a day


def test_ea_day_stop_blocks_new_trades_after_150_dollars_closed_loss():
    r = _run([-4.8] * 20, gap=1800)                      # one day: trades stop once -$150 is closed
    assert r["outcome"] == "open" and r["trades"] <= 7 and r["balance"] >= 10_000 - 7 * 29


def test_flat_list_stays_open_for_a_year():
    r = _run([0.0] * 50)
    assert r["outcome"] == "open" and r["days"] == 365.0 and r["balance"] == 10_000


def test_replay_gate_needs_half_passing_and_under_a_quarter_failing():
    assert E.gate(dict(starts=100, passed=50, failed=24)) and not E.gate(dict(starts=100, passed=49, failed=0)) and not E.gate(dict(starts=100, passed=75, failed=25))


def test_committed_challenge_table_is_162_monthly_starts_and_none_passed():
    c = pd.read_csv(E.CSV)
    assert len(c) == 162 and c.start.iloc[0].startswith("2013-01") and c.start.iloc[-1].startswith("2026-06") and c.start.str[:7].is_unique
    assert (c.outcome == "fail").all() and (c.balance < 10_000).all() and c.days.between(1, 365).all()


def test_e8_brain_preset_keeps_e8_guard_rails_and_is_log_only():
    base, b = _kv("E8_Pro_10K_challenge.set"), _kv("E8_Pro_10K_brain.set")
    rails = ("inp_Stage", "inp_Program", "inp_AccountSize", "inp_FirmDailyLossPct", "inp_FirmMaxLossPct", "inp_PropDailyStopPct", "inp_DailyProfitCapPct",
             "inp_MetalLeverage", "inp_ProfitTarget", "inp_MixRiskPct", "inp_RiskPct", "inp_WeekendLossBudgetPct", "inp_DailyLossLimit", "inp_MainWeight")
    assert all(b[k] == base[k] for k in rails)
    assert b["inp_DryRun"] == "true" and b["inp_MixTargetR"] == "2.0" and float(b["inp_BrainMin"]) == 0.0
    on = sorted(k for k, v in b.items() if k.startswith("inp_W_") and float(v) > 0)
    full = sorted(k for k in on if float(b[k]) == 1.0)
    assert full == ["inp_W_DonchH4", "inp_W_FreshLongH12", "inp_W_NewsDrift"] and b["inp_DonchLastEntryHour"] == "15"    # A419: session brain at full size
    assert sorted(set(on) - set(full)) == ["inp_W_DonchH1", "inp_W_DonchM30", "inp_W_PullM15", "inp_W_PullM5"] and b["inp_MixCushionSizing"] == "true"   # A421
    head = (PRESETS / "E8_Pro_10K_brain.set").read_text().splitlines()[:7]
    assert "LOG-ONLY" in head[0] and "181 passed, 0 failed" in head[3] and "185 of 186" in head[3] and "NOT DONE" in head[4] and "too small to place" in head[6]
    assert float(b["inp_MixRiskPct"]) == E.RISK_PCT and float(b["inp_DailyLossLimit"]) == E.EA_DAY_LOSS and float(b["inp_DailyProfitCapPct"]) == E.EA_DAY_PROFIT_PCT


def test_compile_workflow_compiles_the_ea_and_needs_zero_errors():
    w = (ROOT.parent / ".github" / "workflows" / "ea-compile.yml").read_text()
    assert "runs-on: windows-latest" in w and "MetaEditor64.exe" in w and "EA_XAUUSD.mq5" in w and "contents: read" in w
    assert 'notmatch "\\b0 error"' in w and "EA_XAUUSD.ex5" in w and "secrets." not in w
