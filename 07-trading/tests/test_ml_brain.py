"""A407: the scoring around the public forecasting model (the model itself is not run in the tests)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import ml_brain as M  # noqa: E402


def test_accuracy_scores_model_and_both_baselines_on_the_real_6_bar_move():
    c = np.arange(100, 200, dtype=float); k = np.arange(10, 90); when = pd.date_range("2017-12-01", periods=80, freq="1D").values
    up = M.accuracy(c, k, c[k] + 1.0, when); down = M.accuracy(c, k, c[k] - 1.0, when)
    assert up["all"] == dict(n=80, model=1.0, always_up=1.0, last_6_bars=1.0) and down["all"]["model"] == 0.0
    assert up["first_half"]["n"] + up["second_half"]["n"] == 80 and up["last_two_years"]["n"] == 0


def test_rule_threshold_uses_only_earlier_forecasts():
    n = 900; rng = np.random.default_rng(0); idx = pd.date_range("2026-01-05", periods=n, freq="4h"); c = 2000 + np.cumsum(rng.normal(0, 3, n))
    b = pd.DataFrame(dict(open=c, high=c + 2, low=c - 2, close=c), index=idx); m = pd.DataFrame(dict(open=[c[0]], high=[c[0]], low=[c[0]], close=[c[0]]), index=[idx[0]])
    k = np.arange(30, n); med = c[k] + rng.normal(0, 1, len(k)); lo = c[k] - 5; hi = c[k] + 5
    a = M.rule(m, b, k, med, lo, hi, "4h"); med2 = med.copy(); med2[-100:] += 50.0                 # change only the last 100 forecasts
    b2 = M.rule(m, b, k, med2, lo, hi, "4h")
    early = int(((np.abs(med - c[k]) / 10) > pd.Series(np.abs(med - c[k]) / 10).expanding(min_periods=500).quantile(0.8).shift(1).values)[:-100].sum())
    assert len(a) > 20 and len(b2) > len(a) and early == int(((np.abs(med2 - c[k]) / 10) > pd.Series(np.abs(med2 - c[k]) / 10).expanding(min_periods=500).quantile(0.8).shift(1).values)[:-100].sum())
    assert (a.stop_dist > 0).all() and set(a.side) <= {1, -1} and M.TOP == 0.80 and M.CONTEXT == 256 and M.HORIZON == 6


def test_filter_keeps_trades_the_last_forecast_agrees_with():
    end = pd.date_range("2026-01-05", periods=40, freq="4h").values; c = np.linspace(100, 139, 40); k = np.arange(6, 40)
    med = np.where(k % 2 == 0, c[k] + 1, c[k] - 1)                                                # even bars forecast up, odd bars down
    t_in = pd.DatetimeIndex(end[[10, 11, 20, 21]]) + pd.Timedelta("1min")
    u = pd.DataFrame(dict(t_in=t_in, side=[1, 1, -1, -1], r=[1.0, -1.0, -1.0, 1.0]))
    d, kept = M.filter_test(u, end, c, k, med)
    assert kept.tolist() == [True, False, False, True] and d["kept_r"] == 1.0 and d["skipped_r"] == -1.0 and d["trades"] == 4
    assert d["baseline_kept"] == 2 and M.EDGE == 0.03 and M.TFS == {"4h": 1, "1h": 2, "15min": 8}
