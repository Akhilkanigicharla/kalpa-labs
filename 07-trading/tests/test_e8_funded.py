"""A422: account size, daily profit cap removal, funded stage and payouts."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import brain_v3 as V  # noqa: E402
import e8_account as E  # noqa: E402
import e8_funded as F  # noqa: E402

D0 = 1_600_000_000 // 86400 * 86400


def _days(spec):
    """[(day, usd per 0.01 lot)] -> arrays; every trade opens at 01:00 and closes ten minutes later, stop distance 11."""
    t_in = np.array([D0 + d * 86400 + 3600 for d, _ in spec]); return t_in, t_in + 600, np.full(len(spec), 11.0), np.array([u for _, u in spec], float)


def test_without_the_new_parts_it_is_the_old_replay_trade_for_trade():
    rng = np.random.default_rng(7)
    for seed in range(4):
        n = 600; t_in = D0 + np.sort(rng.integers(0, 900 * 86400, n)); t_out = t_in + rng.integers(600, 5 * 86400, n); dist = rng.uniform(3, 45, n)
        r = rng.choice([2.0, -1.0, 6.0], n, p=[0.36, 0.6, 0.04]); usd = r * (dist + 0.2); w = rng.choice([1.0, 0.5, 0.125], n)
        for start in (D0, D0 + 100 * 86400, D0 + 400 * 86400):
            for cushion in (False, True):
                for risk in (0.30, 0.50):
                    old = E.replay(t_in, t_out, dist, usd, start, risk, V.NO_LIMIT, 60, w, cushion)
                    new = F.simulate(t_in, t_out, dist, usd, start, E.SIZE, risk, w, cushion, 0.01, V.NO_LIMIT, 60, False, False)
                    assert old == new


def test_profit_above_the_daily_cap_is_removed_and_does_not_count_for_the_target():
    a = _days([(0, 125.0), (1, -5.0)])                                           # 4 lots: +500 on day 0 (cap 200), then -20
    assert F.simulate(*a, D0, risk_pct=0.50, horizon_days=5, funded=False)["balance"] == 10_180.0
    assert F.simulate(*a, D0, risk_pct=0.50, horizon_days=5, funded=False, cap_removal=False)["balance"] == 10_480.0
    b = _days([(0, 225.0), (1, -5.0)])                                           # +900 in one day is over the 8% target only on paper
    assert F.simulate(*b, D0, risk_pct=0.50, horizon_days=5, funded=False)["outcome"] == "open"
    assert F.simulate(*b, D0, risk_pct=0.50, horizon_days=5, funded=False, cap_removal=False)["outcome"] == "pass"


CHALLENGE = [(0, 50.0), (1, 50.0), (2, 50.0), (3, 50.0)]                         # four days of +200 = +8%


def test_funded_stage_pays_half_the_profit_and_moves_the_loss_limit_to_the_start_balance():
    a = _days(CHALLENGE + [(5, 50.0), (6, -30.0)])                               # funded: +200, payout, then -120
    r = F.simulate(*a, D0, risk_pct=0.50, payout_at=0.01)
    assert r["challenge"] == "pass" and r["pass_days"] == 3.0
    assert r["payouts"] == 1 and r["paid"] == 80.0 and 6.0 == r["first_pay_days"]   # half of 200 leaves the account, the trader gets 80% of it
    assert r["funded"] == "fail" and r["balance"] == 9_980.0                     # 10,100 - 120 is under the new limit of 10,000
    late = F.simulate(*a, D0, risk_pct=0.50, payout_at=0.04)                     # waiting for 4%: no payout, the old limit (9,200) still holds
    assert late["payouts"] == 0 and late["paid"] == 0.0 and late["funded"] == "alive" and late["balance"] == 10_080.0
    brake = F.simulate(*a, D0, risk_pct=0.50, payout_at=0.01, cushion=True)      # cushion from the new limit: 100 / 800 of the risk, trade too small to place
    assert brake["paid"] == 80.0 and brake["funded"] == "alive" and brake["balance"] == 10_100.0


def test_a_second_payout_needs_new_profit_and_pays_half_of_it_only():
    a = _days(CHALLENGE + [(5, 50.0), (6, 50.0), (7, 50.0), (8, 1.0)])           # funded: +200, +200, +200, +4
    r = F.simulate(*a, D0, risk_pct=0.50, payout_at=0.03)
    assert r["payouts"] == 1 and r["paid"] == 160.0                              # +400 by day 6 -> 200 out, 80% to the trader
    assert r["balance"] == 10_404.0 and r["funded"] == "alive"                   # day 7's +200 is under 3% NEW profit: the old buffer does not count
    every = F.simulate(*a, D0, risk_pct=0.50, payout_at=0.02)
    assert every["payouts"] == 3 and every["paid"] == 240.0 and every["balance"] == 10_304.0


def test_bigger_account_scales_limits_and_lot_cap():
    a = _days(CHALLENGE + [(5, 50.0), (6, -30.0)]); r = F.simulate(*a, D0, size=100_000.0, risk_pct=0.50)
    assert r["challenge"] == "pass" and r["pass_days"] == 3.0                    # 44 lots x 50 = +2,200 a day, counted as +2,000: still four days
    assert F.lots(100_000.0, 1.0, 0.50, 100) == 100 and F.lots(100_000.0, 11.0, 0.50, 100) == 44 and F.lots(10_000.0, 11.0, 0.50, 10) == 4


def test_tally_counts_paid_lost_and_waiting():
    import pandas as pd
    rows = pd.DataFrame([dict(challenge="pass", pass_days=100.0, funded="alive", payouts=2, paid=300.0, first_pay_days=150.0),
                         dict(challenge="pass", pass_days=200.0, funded="fail", payouts=1, paid=80.0, first_pay_days=260.0),
                         dict(challenge="pass", pass_days=50.0, funded="fail", payouts=0, paid=0.0, first_pay_days=None),
                         dict(challenge="fail", pass_days=None, funded=None, payouts=0, paid=0.0, first_pay_days=None),
                         dict(challenge="open", pass_days=None, funded=None, payouts=0, paid=0.0, first_pay_days=None)])
    t = F.tally(rows, 10_000.0)
    assert (t["paid"], t["lost"], t["waiting"], t["passed"]) == (2, 2, 1, 3) and t["mean_paid"] == 76.0 and t["lost_share"] == 0.4 and t["funded_lost_after_payout"] == 1


PRESETS = ROOT / "ea" / "phase5" / "presets"
_kv = lambda n: dict(l.split("=", 1) for l in (PRESETS / n).read_text().splitlines() if "=" in l and not l.startswith(";"))


def test_100k_preset_is_the_10k_session_brain_scaled_by_ten_at_the_pick_risk_and_log_only():
    import json
    a, b = _kv("E8_Pro_10K_brain.set"), _kv("E8_Pro_100K_brain.set"); rep = json.loads((ROOT / "reports" / "funded-withdrawals-2026-12-06.json").read_text())
    for k in ("inp_AccountSize", "inp_ProfitTarget", "inp_DailyLossLimit"):
        assert float(b[k]) == 10 * float(a[k])
    assert float(b["inp_MixMaxLot"]) == 1.0 == float(b["inp_LotHardCap"]) and "inp_MixMaxLot" not in a          # 10 x the 0.10 default
    assert float(b["inp_DailyLossLimit"]) == E.EA_DAY_LOSS * 10 and float(b["inp_AccountSize"]) == F.SIZES[1]
    pick = rep["picks"]["100000"]; assert pick["brain"] == "session" and pick["cushion"] is False and pick["lost_share"] <= F.MAX_LOST
    assert float(b["inp_MixRiskPct"]) == pick["risk"] == float(b["inp_RiskPct"]) and b["inp_DryRun"] == "true"
    same = set(a) - {"inp_AccountSize", "inp_ProfitTarget", "inp_DailyLossLimit", "inp_MixRiskPct", "inp_RiskPct"}
    assert all(a[k] == b[k] for k in same) and set(b) - set(a) == {"inp_MixMaxLot", "inp_LotHardCap"}
    head = (PRESETS / "E8_Pro_100K_brain.set").read_text().splitlines()[:8]
    assert "LOG-ONLY" in head[0] and "Not a reason to buy" in head[0] and "release-v1.0.1-numbers.json" in head[6]     # A431: header numbers come from the release file (tests/test_release.py)
    p10 = rep["picks"]["10000"]; assert p10["brain"] == "session" and p10["cushion"] is False
    on = sorted(k for k, v in a.items() if k.startswith("inp_W_") and float(v) > 0); assert on == ["inp_W_DonchH4", "inp_W_FreshLongH12", "inp_W_NewsDrift"]


def test_report_numbers_quoted_to_akhil():
    import json
    import pandas as pd
    rep = json.loads((ROOT / "reports" / "funded-withdrawals-2026-12-06.json").read_text()); g = pd.DataFrame(rep["grid"]); assert len(g) == 72
    best = g.sort_values("mean_paid_pct", ascending=False).iloc[0]; assert best.brain == "session" and best.mean_paid_pct < 2.0     # no setting paid 2% of the account in 3 years
    c = {(x["brain"], x["risk"], x["cap_removal"]): x["passed"] for x in rep["correction"]}
    assert c[("all-timeframes", 0.5, False)] == 110 and c[("all-timeframes", 0.5, True)] == 76 and c[("session", 0.5, True)] == 183 and c[("session", 0.3, True)] == 180


def test_open_risk_cap_skips_a_trade_that_would_go_over_two_percent():
    t_in = np.array([D0 + 3600, D0 + 3700, D0 + 3800]); t_out = t_in + 86400 * 3; dist = np.full(3, 11.0); usd = np.array([22.0, 22.0, 22.0])
    free = F.simulate(t_in, t_out, dist, usd, D0, risk_pct=0.50, horizon_days=10, funded=False)
    capped = F.simulate(t_in, t_out, dist, usd, D0, risk_pct=0.50, horizon_days=10, funded=False, open_cap_pct=1.0)
    assert free["trades"] == 3 and capped["trades"] == 2              # 4 lots x $11.20 = $44.80 each; three would be $134.40 > 1% of $10,000
    assert capped["balance"] == 10_000.0 + 2 * 4 * 22.0 and free["balance"] == 10_000.0 + 3 * 4 * 22.0
    later = np.array([D0 + 3600, D0 + 3700, D0 + 4 * 86400]); assert F.simulate(later, later + 86400 * 3, dist, usd, D0, risk_pct=0.50, horizon_days=10, funded=False, open_cap_pct=1.0)["trades"] == 3
