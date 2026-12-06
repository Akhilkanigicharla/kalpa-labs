"""A430: the exit walker reproduces the plain trade and applies each new exit as written."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import exits as X  # noqa: E402

#            0      1      2      3      4      5      6      7
O = np.array([100.0, 100.5, 101.5, 102.5, 101.0, 100.2, 99.0, 103.0])
H = np.array([100.6, 101.6, 102.6, 102.8, 101.2, 100.4, 99.2, 104.0])
L = np.array([99.9, 100.4, 101.4, 100.9, 100.1, 99.5, 98.8, 102.9])


def test_no_rule_gives_the_recorded_exit_and_the_stop_with_gap():
    assert X.walk(O, H, L, 0, 7, True, 100.2, 98.2, 103.0, None) == ((103.0 - 100.2) / 2.0, 7)
    r, j = X.walk(O, H, L, 0, 7, True, 100.2, 99.0, 103.0, None); assert j == 6 and abs(r - (99.0 - 100.2) / 1.2) < 1e-12        # bar opens at the stop


def test_breakeven_and_half_off_at_one_r():
    r, j = X.walk(O, H, L, 0, 7, True, 100.2, 99.2, 103.0, "breakeven at +1R")      # +1R = 101.2 reached in minute 1; minute 4 low 100.1 < 100.2
    assert j == 4 and r == 0.0
    r, j = X.walk(O, H, L, 0, 7, True, 100.2, 99.2, 103.0, "half off at +1R"); assert j == 4 and r == 0.5


def test_chandelier_only_tightens_and_uses_completed_bars():
    tidx = np.array([2, 4, 6]); tatr = np.array([0.5, 0.5, 0.5])                     # bars close at minutes 2, 4, 6
    r, j = X.walk(O, H, L, 0, 7, True, 100.2, 97.0, 103.0, None, tidx, tatr)        # at 4: highest high 102.8 - 1.5 = 101.3; minute 4 low 100.1 hits
    assert j == 4 and abs(r - (min(101.3, O[4]) - 100.2) / 3.2) < 1e-12
    r, j = X.walk(O, H, L, 0, 7, True, 100.2, 97.0, 103.0, None, tidx, np.array([9.0, 9.0, 9.0])); assert j == 7 and abs(r - (103.0 - 100.2) / 3.2) < 1e-12


def test_time_exit_sell_pays_the_spread():
    r, j = X.walk(O, H, L, 0, 3, False, 100.0, 105.0, np.nan, None, time_exit=True); assert j == 3 and abs(r - (100.0 - (O[3] + X.SPREAD)) / 5.0) < 1e-12
