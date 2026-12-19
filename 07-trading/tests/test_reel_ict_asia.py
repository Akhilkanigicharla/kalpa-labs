"""T0090 ICT Asian-range sweep (Akhil's 18 Dec 2026 reel): the day rule on hand-made 5-minute London bars. Asian range
is 100-110 in every case."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_ict_asia as A  # noqa: E402

AH, AL = 110.0, 100.0


def run(bars):
    h, l, c = (np.array(x, float) for x in zip(*bars))
    return A.day_setup(h, l, c, AH, AL)


def test_short_after_sweep_of_asian_high_and_close_back_inside():
    # bar 1 sweeps to 111 and closes above; bar 2 makes 111.5 then closes back inside at 109 -> short, extreme 111.5
    assert run([(109, 105, 108), (111, 108, 110.5), (111.5, 108.5, 109), (109, 104, 105)]) == (2, -1, 111.5)


def test_long_is_the_mirror_and_same_bar_wick_counts():
    # one bar wicks to 99.2 and closes back inside at 101 -> long on that bar, extreme 99.2
    assert run([(105, 102, 104), (103, 99.2, 101)]) == (1, 1, 99.2)


def test_no_trigger_when_price_stays_outside_or_inside():
    assert run([(108, 102, 105), (109, 101, 104)]) is None               # never left the range
    assert run([(111, 108, 110.5), (113, 110.2, 112), (114, 111, 113)]) is None   # broke out and stayed out


def test_only_the_side_swept_first_is_traded():
    # the high is swept first; a later bar also breaks the low, but it closes at 104 (back below 110): short, not long
    assert run([(111, 109, 110.5), (110.8, 99, 104)]) == (1, -1, 111.0)
