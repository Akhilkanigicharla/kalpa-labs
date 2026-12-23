"""A555: the COT and GLD inputs are used only once they were public (no lookahead)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import whale_positioning as W  # noqa: E402


def _cot(tmp_path, n=200):
    dates = pd.date_range("2015-01-06", periods=n, freq="7D")                        # Tuesdays
    d = pd.DataFrame({"Report_Date_as_YYYY-MM-DD": dates.strftime("%Y-%m-%d"), "CFTC_Contract_Market_Code": 88691,
                      "Open_Interest_All": 500000.0, "M_Money_Positions_Long_All": np.linspace(1e5, 3e5, n),
                      "M_Money_Positions_Short_All": 5e4})
    other = d.assign(CFTC_Contract_Market_Code=84691)                                  # silver must be dropped
    p = tmp_path / "cot.csv"; pd.concat([d, other]).to_csv(p, index=False)
    return W.cot_frame(p), dates


def test_cot_only_gold_and_public_from_saturday(tmp_path):
    c, dates = _cot(tmp_path)
    assert len(c) == len(dates)
    assert (c.index.dayofweek == 5).all()                                              # usable from Saturday 23:00
    t = pd.DatetimeIndex([dates[10] + pd.Timedelta(days=3)])                           # Friday after the Tuesday
    assert W.at(c, t, "mm_net_share")[0] == c.mm_net_share.iloc[9]                   # still last week's report


def test_skip_masks_follow_side(tmp_path):
    c, dates = _cot(tmp_path)
    t = pd.DataFrame({"side": [1, -1], "t_in": [dates[-1] + pd.Timedelta(days=6)] * 2})
    m = W.masks(t, c, None)
    assert m["W1 crowding"].tolist() == [True, False]                                 # funds at a 3-year high: skip buys
    assert set(m) == {"W1 crowding", "W2 follow the funds"}


def test_gld_skips_preamble(tmp_path):
    p = tmp_path / "gld.csv"
    p.write_text("\ufeffnote\n\"Date\", GLD Close, Total Net Asset Value Tonnes in the Trust\n02-Jan-2020,140,900\n03-Jan-2020,141,\"1,005\"\n")
    g = W.gld_frame(p)
    assert g.t.tolist() == [900.0, 1005.0] and g.index[0] == pd.Timestamp("2020-01-03 23:00")
