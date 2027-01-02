"""A648: the gate file of the four-part demo bot uses only figures that were public."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ea" / "kalpa_gold4"))
import gold4_gate as G


def test_a_figure_counts_only_from_the_day_it_is_public():
    d0 = dt.date(2026, 1, 1); s = [(d0 + dt.timedelta(days=i), 1.0) for i in range(30)] + [(d0 + dt.timedelta(days=30), 0.5)]
    assert G.falling(s, 2, d0 + dt.timedelta(days=31)) is False and G.falling(s, 2, d0 + dt.timedelta(days=32)) is True


def test_too_little_data_is_no_answer():
    assert G.falling([(dt.date(2026, 1, 1), 1.0)], 2, dt.date(2026, 2, 1)) is None
