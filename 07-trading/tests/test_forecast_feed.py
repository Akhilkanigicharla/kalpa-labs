"""A562: the forecast file format the EA reads (CForecastGate.mqh: "YYYY.MM.DD HH:MM,p_up")."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import forecast_feed as F  # noqa: E402


def test_line_format_and_range():
    assert F.line(pd.Timestamp("2026-12-23 10:00"), 0.43219) == "2026.12.23 10:00,0.4322"
    with pytest.raises(ValueError):
        F.line(pd.Timestamp("2026-12-23 10:00"), 1.0)


def test_append_keeps_newest(tmp_path):
    f = tmp_path / "kalpa_forecast.csv"
    for k in range(5):
        F.append(f, f"2026.12.23 0{k}:00,0.5", keep=3)
    assert f.read_text().splitlines() == ["2026.12.23 02:00,0.5", "2026.12.23 03:00,0.5", "2026.12.23 04:00,0.5"]
