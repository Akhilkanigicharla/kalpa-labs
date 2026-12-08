"""A454: candle shape rules."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import candle_group as C  # noqa: E402


def test_hammer_and_star_shapes():
    o, h, l, c = (np.array(x, float) for x in ([10, 10, 10], [10.6, 13, 11], [7, 9.8, 9], [10.5, 10.5, 10]))
    ham, star = C.shapes(o, h, l, c)
    assert list(ham) == [True, False, False] and list(star) == [False, True, False]
