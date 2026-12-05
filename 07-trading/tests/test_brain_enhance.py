"""A421: earned size, ADX gate, cushion sizing."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import brain_enhance as BE  # noqa: E402
import e8_account as E  # noqa: E402


def _bars(n, seed, drift):
    rng = np.random.default_rng(seed); c = 1000 + np.cumsum(rng.normal(drift, 5, n)); h = c + rng.uniform(0.5, 6, n); lo = c - rng.uniform(0.5, 6, n)
    return h, lo, c


def test_adx_matches_an_independent_wilder_average_and_separates_trend_from_chop():
    h, lo, c = _bars(600, 1, 0.5); got = BE.adx(h, lo, c)
    H, Lo, C = pd.Series(h), pd.Series(lo), pd.Series(c); up = H.diff(); dn = -Lo.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0); mdm = dn.where((dn > up) & (dn > 0), 0.0)
    tr = pd.concat([H - Lo, (H - C.shift()).abs(), (Lo - C.shift()).abs()], axis=1).max(axis=1); ew = lambda s: s.iloc[1:].ewm(alpha=1 / 14, adjust=False).mean()
    pdi = 100 * ew(pdm) / ew(tr); mdi = 100 * ew(mdm) / ew(tr); ref = ((pdi - mdi).abs() / (pdi + mdi) * 100).ewm(alpha=1 / 14, adjust=False).mean()
    assert np.isnan(got[:27]).all() and not np.isnan(got[27])
    assert np.allclose(got[300:], ref.values[299:], atol=1e-3)                 # same recursion, different seed: equal once warmed up
    t = np.arange(300.0); assert BE.adx(1000 + 3 * t + 1, 1000 + 3 * t - 1, 1000 + 3 * t)[-1] > 90      # a straight trend
    z = 1000 + 5 * (-1.0) ** t; assert BE.adx(z + 1, z - 1, z)[-1] < 5                                    # pure back-and-forth


def _list(rows):
    t = pd.DataFrame(rows, columns=["strategy", "t_in", "r"]); t["t_in"] = pd.to_datetime(t.t_in); t["t_out"] = t.t_in + pd.Timedelta(hours=1); t["w"] = 0.5
    return t.sort_values("t_in").reset_index(drop=True)


def test_gate_uses_the_last_completed_day_and_never_touches_session_members():
    a = pd.Series([30.0, 10.0], index=pd.to_datetime(["2020-01-02", "2020-01-03"]))          # ADX of 1 Jan known at 2 Jan 00:00, of 2 Jan at 3 Jan 00:00
    t = _list([("X 5min entry, H4 exit", "2020-01-01 12:00", 1), ("X 5min entry, H4 exit", "2020-01-02 12:00", 1), ("X 5min entry, H4 exit", "2020-01-03 12:00", 1),
               ("12h buy", "2020-01-01 12:00", 1), ("Donchian H4", "2020-01-03 12:00", 1), ("News drift", "2020-01-03 13:00", 1)])
    keep = dict(zip(zip(t.strategy, t.t_in.dt.day), BE.gate(t, a)))
    assert not keep[("X 5min entry, H4 exit", 1)]                                                         # no completed day yet
    assert keep[("X 5min entry, H4 exit", 2)] and not keep[("X 5min entry, H4 exit", 3)]
    assert keep[("12h buy", 1)] and keep[("Donchian H4", 3)] and keep[("News drift", 3)]


def test_earned_size_uses_only_the_past_and_needs_100_trades_and_a_positive_record():
    rng = np.random.default_rng(3); days = pd.date_range("2015-01-01", "2016-12-30", freq="D")
    ref = [("12h buy", d, x) for d, x in zip(days[:400], rng.choice([2.0, -1.0], 400, p=[0.45, 0.55]))]
    same = [("M same", d, r) for (_, d, r) in ref]                                                         # the reference record under another name
    few = [("M few", d, 2.0) for d in days[:50]]; bad = [("M bad", d, -0.1 + 0.01 * (i % 2)) for i, d in enumerate(days[:300])]
    late = [("M late", d, -1.0) for d in days[:200]] + [("M late", pd.Timestamp("2017-03-01") + pd.Timedelta(days=i), 50.0) for i in range(200)]
    t = _list(ref + same + few + bad + late); w17 = BE.earned_at(t, pd.Timestamp("2017-01-01")); w16 = BE.earned_at(t, pd.Timestamp("2016-01-01"))
    assert w17 == {"M bad": 0.0, "M few": 0.0, "M late": 0.0, "M same": 1.0}                               # the 2017 winners of "M late" are not seen
    assert 0 < BE.earned_at(t, pd.Timestamp("2018-01-01"))["M late"] <= 1.0                                # ...until the year after
    assert w16["M same"] == 1.0 and set(w16.values()) == {0.0, 1.0}
    w = BE.earned(t); assert (w[t.strategy == "12h buy"] == 1.0).all() and (w[(t.strategy == "M late") & (t.t_in.dt.year == 2017)] == 0.0).all()
    assert (w[(t.strategy == "M same") & (t.t_in.dt.year == 2015)] == 0.0).all()                           # nothing proven before the first 1 January


def test_cushion_sizing_shrinks_risk_with_the_room_left():
    d0 = 1_600_000_000 // 86400 * 86400; t_in = np.array([d0 + 3600, d0 + 86400 + 3600]); t_out = t_in + 600; dist = np.array([10.0, 10.0]); usd = np.array([-50.0, 10.0])
    plain = E.replay(t_in, t_out, dist, usd, d0, 0.50, 5); cush = E.replay(t_in, t_out, dist, usd, d0, 0.50, 5, cushion=True)
    assert plain["balance"] == 9840.0          # 4 lots lose 200, then 4 lots win 40
    assert cush["balance"] == 9830.0           # same first trade (full cushion), then 0.50% x 600/800 of 9,800 = 36.75 -> 3 lots
    assert E.lots(9200.0, 10.0, 0.50 * 0.0) == 0


EA = ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh"
PRESETS = ROOT / "ea" / "phase5" / "presets"


def _cushion_mql(equity, size, max_pct, on=True):
    """CMixEngine::CushionMult transcribed line for line."""
    if not on:
        return 1.0
    room = size * max_pct / 100.0
    if room <= 0:
        return 1.0
    left = equity - (size - room)
    return max(0.0, min(1.0, left / room))


def test_ea_cushion_is_the_replay_formula_and_is_off_by_default():
    import re
    src = EA.read_text(); body = src.split("double CushionMult()")[1].split("double Lot(")[0]
    for line in ("if(!inp_MixCushionSizing) return 1.0;", "double room = inp_AccountSize * inp_FirmMaxLossPct / 100.0;", "if(room <= 0) return 1.0;",
                 "double left = AccountInfoDouble(ACCOUNT_EQUITY) - (inp_AccountSize - room);", "return MathMax(0.0, MathMin(1.0, left / room));"):
        assert line in body
    assert re.search(r"input bool\s+inp_MixCushionSizing\s*=\s*false;", src) and src.count("* StageRiskMult() * CushionMult();") == 1
    for bal in (9000.0, 9200.0, 9300.0, 9600.0, 9999.0, 10000.0, 10800.0):
        assert abs(_cushion_mql(bal, E.SIZE, 8.0) - min(1.0, max(0.0, (bal - E.FLOOR) / (E.SIZE - E.FLOOR)))) < 1e-12
    assert _cushion_mql(9600.0, E.SIZE, 8.0, on=False) == 1.0 and _cushion_mql(9600.0, E.SIZE, 0.0) == 1.0


def test_e8_preset_carries_the_pick_and_every_other_preset_is_untouched():
    import json
    rep = json.loads((ROOT / "reports" / "brain-enhance-2026-12-05.json").read_text()); assert rep["pick"] == "earned size + cushion sizing"
    kv = lambda n: dict(l.split("=", 1) for l in (PRESETS / n).read_text().splitlines() if "=" in l and not l.startswith(";"))
    w = rep["weights_by_year"]["2027"]; b = kv("E8_Pro_10K_brain.set")
    assert float(b["inp_W_DonchH1"]) == w["Donchian H1 (H4 trend, Asia/London)"] and float(b["inp_W_DonchM30"]) == w["Donchian M30 (H4 trend, Asia/London)"]
    assert float(b["inp_W_PullM15"]) == w["X 15min entry, H4 exit"] and float(b["inp_W_PullM5"]) == w["X 5min entry, H4 exit"]
    assert b["inp_MixCushionSizing"] == "true" and b["inp_DryRun"] == "true" and float(b["inp_FirmMaxLossPct"]) == 100 * (E.SIZE - E.FLOOR) / E.SIZE
    for name in ("Demo_AllTF_10K.set", "Demo_SessionBrain_10K.set", "Demo_BrainV3_10K.set", "E8_Pro_10K_challenge.set"):
        assert "inp_MixCushionSizing" not in kv(name)
    r = rep["rows"]; s, p = r["session brain"], r[rep["pick"]]
    assert p["r_a_year"] > s["r_a_year"] and p["e8"]["0.50%"]["passed"] >= s["e8"]["0.50%"]["passed"] and p["e8"]["0.50%"]["failed"] == 0
