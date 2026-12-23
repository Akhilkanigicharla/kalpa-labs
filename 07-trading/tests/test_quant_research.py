"""A559b research agent: COT reading and arXiv papers become testable rules."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import quant_research as QR  # noqa: E402

FEED = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
<entry><id>http://arxiv.org/abs/2612.00001v1</id><published>2026-12-20T00:00:00Z</published>
<title>Gold price
 forecasting with news sentiment</title><summary>We use sentiment.</summary></entry></feed>"""


def test_papers_to_queue(tmp_path):
    f = tmp_path / "a.xml"; f.write_text(FEED)
    pp = QR.papers(str(f))
    assert pp[0]["title"] == "Gold price forecasting with news sentiment" and pp[0]["rule_to_test"].startswith("news sentiment")
    q = tmp_path / "q.csv"
    assert QR.queue(pp, q) == 1 and QR.queue(pp, q) == 0                            # no duplicates
    assert "New research to read" in QR.lines({}, pp)[0]


def test_cot_crowded_long(tmp_path):
    n = 200; dates = pd.date_range("2015-01-06", periods=n, freq="7D")
    pd.DataFrame({"Report_Date_as_YYYY-MM-DD": dates.strftime("%Y-%m-%d"), "CFTC_Contract_Market_Code": "088691",
                  "Open_Interest_All": 5e5, "M_Money_Positions_Long_All": np.linspace(1e5, 3e5, n),
                  "M_Money_Positions_Short_All": 5e4}).to_csv(tmp_path / "c.csv", index=False)
    c = QR.cot_now(str(tmp_path / "c.csv"))
    assert c["available"] and c["reading"].startswith("crowded long") and QR.cot_now(None) == {"available": False}
