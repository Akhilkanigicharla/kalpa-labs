"""A593: the final gold brain. The inputs are worked out by the EA's own files, compiled with g++ (research/fb_core.py), so these
tests check the code that trades: values worked out by hand, no later price ever used, the model file read back exactly, the
trailing steps of the test and of the bot the same, the setup numbers right, and the demo preset changing only what it says."""
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]; EA = ROOT / "ea" / "phase5" / "EA_XAUUSD"; EXE = EA / "Execution"; P = ROOT / "ea" / "phase5" / "presets"
sys.path[:0] = [str(ROOT / "research"), str(ROOT / "research" / "validation"), str(ROOT / "ea" / "cloud")]
pytest.importorskip("numba"); pytest.importorskip("lightgbm")
import fb_core as C  # noqa: E402
import fb_export as X  # noqa: E402
import fb_run as R  # noqa: E402
import gq_sim as Q  # noqa: E402
import market_feed as M  # noqa: E402

gpp = pytest.mark.skipif(not shutil.which("g++"), reason="g++ missing")


def bars(days=170, seed=1):
    rng = np.random.default_rng(seed); i = pd.date_range("2026-01-05", periods=days * 1440, freq="min"); i = i[(i.weekday < 5) & (i.hour >= 1)]
    c = 3000 * np.exp(np.cumsum(rng.normal(0, 2e-4, len(i)))); o = np.r_[c[0], c[:-1]]; w = np.abs(rng.normal(0, .4, len(i)))
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + w, low=np.minimum(o, c) - w, close=c, vol=rng.integers(5, 200, len(i)).astype(float)), index=i)


@gpp
def test_inputs_match_a_plain_python_count():
    m = bars(); h = C.hourly(m); ti = m.index[[-3000, -1500, -700]]; s = np.array([1, -1, 1]); f = C.inputs(m, h, ti, s, np.full(3, 6.0), np.full((3, C.CTX), 0.5))
    for j, t in enumerate(ti):
        z = m[m.index < t]; p = z.close.iloc[-1]; q = z.iloc[-60:]; r = q.high - q.low
        assert f["of_60"][j] == pytest.approx(s[j] * (q.vol * (2 * q.close - q.high - q.low) / r).sum() / q.vol.sum())
        d = z[z.index >= t.normalize()]; tp = (d.high + d.low + d.close) / 3; vw = (tp * d.vol).sum() / d.vol.sum(); sd = np.sqrt((d.vol * (tp - vw) ** 2).sum() / d.vol.sum())
        assert f["vw_z"][j] == pytest.approx(s[j] * (p - vw) / sd)
        k = z.iloc[-1440:]; lo, hi = k.low.min(), k.high.max(); g = np.clip((((k.high + k.low + k.close) / 3 - lo) / ((hi - lo) / 60)).astype(int), 0, 59); v = np.bincount(g, k.vol, 60); poc = lo + (v.argmax() + .5) * (hi - lo) / 60
        b = z.resample("h").agg(dict(open="first", high="max", low="min", close="last")).dropna(); b = b[b.index + pd.Timedelta(hours=1) <= t]; pc = b.close.shift()
        atr = np.maximum(b.high - b.low, np.maximum((b.high - pc).abs(), (b.low - pc).abs())).iloc[-14:].mean(); assert f["vp1_poc"][j] == pytest.approx(s[j] * (p - poc) / atr)
        n = 0                                                                      # open H1 fair value gaps of the last 240 hours, up minus down
        A = np.maximum(b.high - b.low, np.maximum((b.high - pc).abs(), (b.low - pc).abs())).rolling(14).mean().values; H, L = b.high.values, b.low.values
        for i in range(len(b) - 240, len(b)):
            if L[i] - H[i - 2] > .15 * A[i]:
                n += not (L[i + 1:] <= H[i - 2]).any()
            elif L[i - 2] - H[i] > .15 * A[i]:
                n -= not (H[i + 1:] >= L[i - 2]).any()
        assert f["fvg_h1_net"][j] == s[j] * n and f["month"][j] == t.month and f["wday"][j] == t.weekday() and f["hour"][j] == t.hour


@gpp
def test_no_input_sees_a_later_price():
    m = bars(seed=4); rng = np.random.default_rng(2); ctx = np.full((1, C.CTX), 0.1)
    for t in m.index[rng.integers(len(m) - 20000, len(m) - 100, 12)]:
        z = m.copy(); k = z.index >= t; z.loc[k] = z.loc[k].values * rng.uniform(.7, 1.3, (int(k.sum()), 5)); a, b = (C.inputs(x, C.hourly(x), [t], [1], [6.0], ctx) for x in (m, z)); pd.testing.assert_frame_equal(a, b)


@gpp
def test_bot_reads_the_model_exactly_and_names_match():
    z = np.load(ROOT / "research" / "validation" / "fb-parity-rows.npz"); assert np.abs(X.score(z["X"]) - z["S"]).max() < 1e-12
    src = X.MODEL.read_text(); names = re.findall(r'"([^"]+)"', src[src.index("FB_NAMES"):src.index("};")]); m = bars(days=150)
    f = C.inputs(m, C.hourly(m), m.index[[-10]], [1], [6.0], np.zeros((1, C.CTX))); assert list(f.columns) == names and len(names) == int(re.search(r"FB_NIN (\d+)", src).group(1))


def test_setup_numbers_are_the_mix_engines():
    mix = (EXE / "CMixEngine.mqh").read_text(); defs = {n: int(i) for i, n in re.findall(r'Def\((\d+),\s*"([^"]+)"', mix)}; b = (EXE / "CFinalBrain.mqh").read_text()
    idx = [int(x) for x in re.search(r"FB_INDEX\[\] = \{([^}]*)\}", b).group(1).split(",")]; setups = re.search(r'FB_SETUPS "([^"]+)"', X.MODEL.read_text()).group(1).split("|")
    assert setups == R.SETUPS and idx == [defs[n] for n in setups]


def test_both_trailing_styles_keep_his_rule_and_match_the_simulation():
    lock = (EXE / "CProfitLock.mqh").read_text()
    for which, sim in ((1, Q.EXITS["A"]), (2, R.WIDE)):
        v = {k: float(x) for k, x in re.findall(r"p\.(\w+) = ([\d.]+);", re.search(rf"if\(which == {which}\) \{{(.*?)return; \}}", lock).group(1))}
        assert tuple(v[k] for k in ("at", "r", "s2at", "s2r", "s3at", "s3r", "keep_from", "keep_share")) == sim
        assert v["at"] == 0.5 and v["r"] == 0.05 and v["trail"] == 0 and v["atr_from"] == 0      # his first step: entry + costs at +0.5R
    assert "inp_FinalBrain == 1) Set(p, CFinalBrain::Style(" in lock


def _set(name):
    return {x.split("=", 1)[0]: x.split("=", 1)[1].strip() for x in (P / name).read_text().splitlines() if "=" in x and not x.startswith(";")}


def test_preset_changes_only_the_brain_and_the_three_setups():
    a, b = _set("Demo_v26b_rule_10K.set"), _set("Demo_v27_final_10K.set")
    assert {k: v for k, v in b.items() if a.get(k) != v} == {"inp_FinalBrain": "1", "inp_FbSizeMax": "3.0", "inp_W_EMT": "0.125", "inp_W_VwapFail": "0.125", "inp_W_FriendSMC": "0.125", "inp_FbWiderSteps": "false"} and set(a) <= set(b)
    assert b["inp_NoLossClose"] == "1" and b["inp_MaxDailyTrades"] == "10" and b["inp_PropDailyStopPct"] == "1.0"
    assert "Demo_v27_final_10K.set" in (ROOT.parent / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()


def test_market_feed_waits_for_the_release():
    csv = "observation_date,VIXCLS\n" + "\n".join(f"2026-12-{d:02d},{d}" for d in (10, 11, 14, 15, 16, 17, 18)) + "\n2026-12-21,.\n"
    assert M.fred(csv, dt.datetime(2026, 12, 21, 21, 0)) == (17.0, 7.0) and M.fred(csv, dt.datetime(2026, 12, 21, 22, 0)) == (18.0, 7.0)     # Friday's value counts from Tuesday 00:00 server
    rows = [dict(report_date_as_yyyy_mm_dd=f"2026-{d}T00:00:00.000", open_interest_all="100", m_money_positions_long_all=str(n), m_money_positions_short_all="10") for d, n in (("11-17", 20), ("11-24", 30), ("12-01", 40), ("12-08", 50), ("12-15", 60))]
    import json
    assert M.cot(json.dumps(rows), dt.datetime(2026, 12, 19, 0, 0)) == pytest.approx((0.5, 0.4)) and M.cot(json.dumps(rows), dt.datetime(2026, 12, 18, 21, 0))[0] == pytest.approx(0.4)


def test_training_uses_the_same_release_times(tmp_path):
    import gq_inputs as G
    d = pd.bdate_range("2026-11-02", "2026-12-18"); f = tmp_path / "m.csv"; pd.DataFrame(dict(date=d, dxy=1.0, ry=np.arange(len(d)) * 1.0, us10=1.0, vix=np.arange(len(d)) * 1.0)).to_csv(f, index=False); mac = G.macro_frame(f)
    text = "date,VIX\n" + "\n".join(f"{a:%Y-%m-%d},{i}" for i, a in enumerate(d))
    for srv in pd.date_range("2026-12-08 01:00", "2026-12-19 23:00", freq="7h"):
        x = G.ffill_at(mac, [srv]); got = M.fred(text, (srv - pd.Timedelta(hours=2)).to_pydatetime()); assert got == (x.mac_vix_lvl.iloc[0], x.mac_vix_chg5.iloc[0])
