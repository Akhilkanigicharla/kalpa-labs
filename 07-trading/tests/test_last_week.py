"""A423: open trades are kept and marked at the last price; the research module is left as it was."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import last_week as LW  # noqa: E402
import new_families as N  # noqa: E402


def test_a_trade_past_the_data_is_kept_and_closed_at_the_last_open():
    o = np.array([100.0, 101, 102, 103, 104]); h = o + 0.5; l = o - 0.5; closed = np.zeros(5, bool)
    args = (closed, np.array([1]), np.array([1]), np.array([np.nan]), np.array([5.0]), np.array([np.nan]), np.array([np.nan]), np.array([99]), 0.2, 1.5)
    assert len(N._run(o, h, l, *args)[0]) == 0                       # the research lists drop it
    k, a, b, en, st, ex = LW._keep_open(o, h, l, *args)
    assert list(a) == [1] and list(b) == [4] and en[0] == 101.2 and ex[0] == 104.0


def test_members_puts_the_original_runner_back(monkeypatch):
    before = N._run
    monkeypatch.setattr(LW.L, "load", lambda _: (_ for _ in ()).throw(RuntimeError("stop")))
    try:
        LW.members("x", "y")
    except RuntimeError:
        pass
    assert N._run is before
