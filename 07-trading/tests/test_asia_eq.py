"""A466: the failure-swing rule (sweep, retrace that fails, displacement close), short and its mirror."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import asia_eq as A  # noqa: E402

F = pd.DataFrame(dict(open=[9.5, 10.2, 9.4, 9.3, 9.5, 9.0], high=[9.8, 10.5, 9.6, 9.6, 9.9, 9.2],
                      low=[9.2, 9.6, 9.1, 9.1, 9.4, 8.6], close=[9.6, 9.8, 9.2, 9.4, 9.6, 8.8]))


def test_short_and_mirror_long():
    assert A.day_setup(F, -1, 10.0) == (5, 10.5)
    g = pd.DataFrame(dict(open=-F.open, high=-F.low, low=-F.high, close=-F.close))
    assert A.day_setup(g, 1, -10.0) == (5, -10.5)


def test_taking_the_sweep_high_cancels():
    f = F.copy(); f.loc[4, "high"] = 10.6
    assert A.day_setup(f, -1, 10.0) is None
