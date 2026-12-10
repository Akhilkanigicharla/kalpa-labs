"""A469: skill summary and the walk-forward never trains on a trade that closes inside the test year."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import selector_brain as S  # noqa: E402


def test_skill_splits_on_zero_and_ignores_unscored():
    s = S.skill(np.array([1.0, -1.0, 2.0, 5.0]), np.array([0.1, -0.2, 0.0, np.nan]))
    assert s == dict(n_take=2, r_take=1.5, n_skip=1, r_skip=-1.0)


def test_training_cut_is_close_time_before_the_test_year():
    src = (Path(S.__file__)).read_text()
    assert 'tr = t_out < np.datetime64(f"{Y}-01-01"); te = yr == Y' in src
