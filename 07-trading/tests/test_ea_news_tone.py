"""A471: gold-news tone inputs of the ML gate. (1) the fetcher's day maths, (2) the research inputs on a hand example,
(3) CMlGate.NewsCalc, transcribed line for line, equals research tone_inputs() on random series with gaps,
(4) the exported 26-input trees (CMlNews_model.mqh read back) give the trained probabilities, (5) wiring and presets."""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation")); sys.path.insert(0, str(ROOT / "ea" / "cloud"))
import ml_export as X  # noqa: E402
import news_tone as N  # noqa: E402
import news_tone_gate as G  # noqa: E402

EX = ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution"
MIX, GATE = ((EX / f).read_text() for f in ("CMixEngine.mqh", "CMlGate.mqh"))


def test_fetcher_day_maths_and_bad_input(tmp_path):
    t = "Date,Series,Value\n2024-01-02 00:00:00,Average Tone,-1.0\n2024-01-02 12:00:00,Average Tone,3.0\n2024-01-03 00:00:00,Average Tone,2.0\nbad,row\n"
    v = "Date,Series,Value\n2024-01-02 00:00:00,Article Count,10\n2024-01-02 12:00:00,Article Count,30\n2024-01-03 00:00:00,Article Count,0\n"
    assert N.daily(N.bins(t), N.bins(v, "count")) == {"20240102": (2.0, 40.0)}          # article-weighted; a day with no article is left out
    assert N.bins("<html>error</html>") == {} and N.daily({}, {}) == {}
    f = tmp_path / "x.csv"; f.write_text("day,tone,vol\n2024.01.02,2.0000,40\nrubbish\n2024.13.99,x,y\n")
    assert N.load(str(f)) == {"20240102": (2.0, 40.0)}
    assert N.main(["news_tone.py"]) == 2 and N.main(["news_tone.py", "o.csv", "1999; rm -rf"]) == 2   # hostile start date is refused
    assert "gdeltproject.org" in N.__doc__ and N.TIMEOUT > 0 and N.TRIES > 1


def _frame(tone, vol, start="2024-01-01"):
    return pd.DataFrame(dict(tone=tone, vol=vol), index=pd.date_range(start, periods=len(tone), freq="1D"))


def test_inputs_hand_example_use_only_earlier_days():
    tone = [1.0] * 30 + [2.0, np.nan, 4.0, 9.0]; vol = [10.0] * 30 + [20.0, 0.0, 30.0, 99.0]
    g = _frame(tone, vol); day = pd.DatetimeIndex(["2024-02-02", "2024-02-01", "2024-01-30"])   # index 32, 31, 29
    r = G.tone_inputs(g, day, np.array([1.0, -1.0, 1.0]))
    # day index 32: yesterday (31) has no article -> latest is day 30 (2.0); 5 days before = 27..31 -> tones 1,1,1,2 ; vol 10+10+10+20+0
    assert r.news_tone_1d[0] == 2.0 and math.isclose(r.news_tone_5d[0], 1.25) and math.isclose(r.news_vol_rel[0], 50 / ((28 * 10 + 20) / 6))
    assert r.news_tone_1d[1] == -2.0                                                      # short trade: sign flipped
    assert np.isnan(r.news_tone_1d[2]) and np.isnan(r.news_vol_rel[2])                    # under 30 days of history: not available
    g2 = g.copy(); g2.iloc[33] = [-50.0, 1e6]                                             # the trade day itself and later never matter
    assert G.tone_inputs(g2, day, np.array([1.0, -1.0, 1.0])).equals(r)


def _news_calc(day, tone, vol, today, side):
    """CMlGate::NewsCalc, line for line."""
    if len(day) < 1:
        return None
    tn = [0.0] * 31; vl = [0.0] * 31; has = [False] * 31; first = day[0]
    for j in range(len(day)):
        if day[j] < first:
            first = day[j]
        k = today - day[j]
        if 1 <= k <= 30 and vol[j] > 0:
            tn[k] = tone[j]; vl[k] = vol[j]; has[k] = True
    if first > today - 30:
        return None
    k1 = 0
    for k in range(1, 4):
        if k1 == 0 and has[k]:
            k1 = k
    if k1 == 0:
        return None
    s5 = v5 = v30 = 0.0; n5 = 0
    for k in range(1, 31):
        v30 += vl[k]
        if k <= 5:
            v5 += vl[k]
            if has[k]:
                s5 += tn[k]; n5 += 1
    if v30 <= 0:
        return None
    return side * tn[k1], side * s5 / n5, v5 / (v30 / 6.0)


def test_ea_news_calc_equals_research_inputs():
    rng = np.random.default_rng(5); n = 400
    vol = np.where(rng.random(n) < 0.25, 0.0, rng.integers(1, 300, n).astype(float)); vol[100:106] = 0.0   # gaps, one of 6 days
    tone = np.where(vol > 0, rng.normal(0, 2, n).round(4), np.nan); g = _frame(tone, vol)
    rows = [(i, tone[i], vol[i]) for i in range(n) if vol[i] > 0]                         # the server file has only days with articles
    d0 = int(g.index[0].value // 86_400_000_000_000); day = [d0 + i for i, _, _ in rows]; tn = [a for _, a, _ in rows]; vl = [b for _, _, b in rows]
    side = np.where(rng.random(n) > 0.5, 1.0, -1.0); R = G.tone_inputs(g, g.index, side); seen_none = seen = 0
    for i in range(n):
        got = _news_calc(day, tn, vl, d0 + i, side[i])
        if got is None:
            assert np.isnan(R.news_tone_1d[i]), i; seen_none += 1
        else:
            for a, b in zip(got, R.iloc[i].values):
                assert math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9), (i, got, R.iloc[i].values)
            seen += 1
    assert seen > 300 and seen_none >= 30
    for line in ("if(k >= 1 && k <= 30 && vol[j] > 0)", "if(first > today - 30) return false;", "for(int k = 1; k <= 3 && k1 == 0; k++) if(has[k]) k1 = k;",
                 "t1 = side * tn[k1]; t5 = side * s5 / n5; rel = v5 / (v30 / 6.0);", "s_day[m] = (long)d / 86400;"):
        assert line in GATE, line


def _arr(src, name, typ=float):
    m = re.search(r"const \w+ " + name + r"\[\] = \{([^}]*)\};", src); return [typ(v) for v in m.group(1).split(",")]


def test_exported_news_trees_give_the_trained_probability():
    rep = json.loads((ROOT / "reports" / "ml-export-news-2026-12-10.json").read_text())
    assert rep["max_abs_diff"] < 1e-6 and rep["trees"] == [300, 300, 400] and rep["inputs"][-3:] == G.NEWS_F and len(rep["inputs"]) == 26
    src = (EX / "CMlNews_model.mqh").read_text(); model = []
    for tag in ("LG", "XG", "ET"):
        F, T, L, R, V, Mo, C = (_arr(src, f"MLN_{tag}_{k}", t) for k, t in (("F", int), ("T", float), ("L", int), ("R", int), ("V", float), ("M", int), ("C", int)))
        nodes = [dict(f=F[i], t=T[i], l=L[i], r=R[i], v=V[i], mode=Mo[i] // 100, dl=(Mo[i] // 10) % 10, nz=Mo[i] % 10, cat=C[i]) for i in range(len(F))]
        model.append((nodes, _arr(src, f"MLN_{tag}_ROOT", int)))
    margin = float(re.search(r"#define MLN_XGB_MARGIN (\S+)", src).group(1))
    sample = json.loads((ROOT / "tests" / "fixtures" / "ml_news_sample.json").read_text()); assert len(sample) >= 20
    for s in sample:
        x = [float("nan") if v is None else v for v in s["x"]]
        assert not math.isnan(x[23]) and abs(X.prob(tuple(model), x, margin) - s["p"]) < 1e-6
    assert "MLG_BASE" not in src and "MLN_FILE" in GATE and "#define MLN_NF 26" in GATE


def test_wiring_presets_and_server_timer():
    assert "input bool     inp_MixMLNews         = false;" in MIX
    assert "if(inp_MixMLNews && CMlGate::NewsInputs(ti - (TimeTradeServer() - TimeGMT()), side, n1, n5, nv))" in MIX
    assert "p = CMlGate::ProbNews(x2, nan2);" in MIX and 'news file not ready: 23 inputs' in MIX and "bool ok = (p >= b);" in MIX
    P = ROOT / "ea" / "phase5" / "presets"
    for sz in ("10K", "100K"):
        a = (P / f"Demo_v14_{sz}.set").read_text(); b = (P / f"Demo_v12_{sz}.set").read_text()
        assert "inp_MixMLNews=true" in a and "inp_MixMLGate=true" in a
        keep = lambda s: sorted(l for l in s.splitlines() if l and not l.startswith(";") and not l.startswith("inp_MixMLNews"))
        assert keep(a) == keep(b)                                                       # v1.4 = v1.2 + the news switch, nothing else
        assert "inp_MixMLNews" not in b and "inp_MixMLNews" not in (P / f"Demo_v13_FTMO2Step_{sz}.set").read_text()
    sh = (ROOT / "ea" / "cloud" / "setup_mt5_free_cloud.sh").read_text()
    assert "kalpa-news.timer" in sh and "OnUnitActiveSec=30min" in sh and 'MQL5/Files/kalpa_news_tone.csv' in sh and "User=${MT5_USER}" in sh
