"""A470: news inputs use only headlines dated before the trade's day."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import news_sentiment_gate as G  # noqa: E402


def test_only_earlier_days_count():
    news = pd.DataFrame({"Dates": ["01-01-2015", "01-01-2015", "02-01-2015", "06-01-2015"], "Price Sentiment": ["positive", "none", "negative", "positive"]})
    g = G.daily(news); f = G.at_entry(g, pd.to_datetime(["2015-01-02 10:00:00", "2015-01-06 10:00:00"]).values, np.array([1.0, -1.0]))
    assert f.news_sent_1d.iat[0] == 0.5            # 1 Jan: (+1 + 0) / 2; 2 Jan's own headline is not used
    assert np.isnan(f.news_sent_1d.iat[1]) and f.news_n_5d.iat[1] == 3 and abs(f.news_sent_5d.iat[1] - 0.0) < 1e-12
