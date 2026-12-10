"""A462: order-block grading."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import ob_strength as O  # noqa: E402


def test_grades_by_impulse_size():
    o = np.array([10.0, 9.6, 10.5, 11.5, 12.5]); c = np.array([9.5, 10.6, 11.5, 12.5, 13.5])
    h = np.maximum(o, c) + 0.1; l = np.minimum(o, c) - 0.1; atr = np.full(5, 1.0)
    assert O.grade(o, h, l, c, atr, 0, 1) == "strong"
    assert O.grade(o, h, l, c, np.full(5, 2.0), 0, 1) == "normal"
    assert O.grade(o, h, l, c, atr, 0, -1) is None
