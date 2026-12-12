"""A434: the EA's Williams breakout (CMixEngine.mqh WillSignal + the MIX_WILL exit in Housekeep), transcribed line for
line, gives the same entries, stops and exits as research/world_cup.py williams() on random minute data."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import new_families as N  # noqa: E402
import world_cup as W  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
PRESETS = ROOT / "ea" / "phase5" / "presets"


def _m1(days=45, seed=0):
    rng = np.random.default_rng(seed); rows = []; p = 1800.0
    for k in range(days):
        day = pd.Timestamp("2021-03-01") + pd.Timedelta(days=k)
        if day.weekday() >= 5:
            continue
        for i in range(60, 60 * 23):                                  # 01:00 to 22:59 server, like gold
            p += rng.normal(0, 0.6); rows.append((day + pd.Timedelta(minutes=i), p, p + abs(rng.normal(0, 0.3)), p - abs(rng.normal(0, 0.3)), p))
    return pd.DataFrame(rows, columns=["t", "open", "high", "low", "close"]).set_index("t")


def _mql_signals(m):
    """WillSignal called on every closed M1 bar (the EA acts on the next minute): (ei, side, dist). The loop from the day's
    first bar to the closed bar stops at the first cross, so it is the same for every bar of a day: computed once per day."""
    d = W.daily(m); out = []
    for j in range(1, len(d)):
        rg = d.high.iat[j - 1] - d.low.iat[j - 1]; op = d.open.iat[j]
        if rg <= 0:
            continue
        up, dn = op + 0.5 * rg, op - 0.5 * rg
        for q in range(d["first"].iat[j], d.end.iat[j]):              # q from s_day down to s_bar (oldest first)
            u = m.high.iat[q] >= up; dd = m.low.iat[q] <= dn
            if not u and not dd:
                continue
            if not (u and dd):                                         # WillSignal is true only when k == q
                out.append((q + 1, 1 if u else -1, max(0.5 * rg, 1.5)))
            break
    return out


def _mql_exit(m, ei, side, en):
    """Housekeep's MIX_WILL branch at each new day's first tick: bailout if the day open is in profit, else on day 6."""
    d = W.daily(m); j = int(np.searchsorted(d["first"].values, ei, side="right") - 1)
    for q in range(j + 1, len(d)):
        wk = q - j; wop = d.open.iat[q]
        bail = (wop > en) if side == 1 else (wop + N.SPREAD < en)
        if bail or wk >= 6:
            return int(d["first"].iat[q])
    return -1


def test_entries_stops_and_exits_match_the_research_rule():
    for seed in range(3):
        m = _m1(seed=seed); ref = W.williams(m); got = _mql_signals(m)
        o = m.open.values; en = lambda g: o[g[0]] + N.SPREAD if g[1] > 0 else o[g[0]]
        got = [g for g in got if g[0] < len(m) and m.index[g[0]].normalize() == m.index[g[0] - 1].normalize() and _mql_exit(m, g[0], g[1], en(g)) != -1]
        #   research drops a trade whose exit day is past the end of the data, and a cross in a day's last minute; the EA trades both
        assert [(int(a), int(b)) for a, b in zip(ref.ei, ref.side)] == [(a, b) for a, b, _ in got[:len(ref)]] and len(got) == len(ref)
        assert np.allclose(ref.stop_dist.values, [c for _, _, c in got])
        o = m.open.values
        for r in ref.itertuples():
            en = o[r.ei] + N.SPREAD if r.side > 0 else o[r.ei]
            assert _mql_exit(m, r.ei, r.side, en) == r.xi


def test_source_has_the_transcribed_lines_and_is_off_by_default():
    sig = MIX[MIX.index("bool WillSignal("):MIX.index("void SendMarket(")]
    for line in ("double up = op + 0.5 * rg, dn = op - 0.5 * rg;", "if(iTime(EA_SYMBOL, PERIOD_M1, s_day) < day0) s_day--;",
                 "for(int q = s_day; q >= s_bar; q--)", "if(q != s_bar || (u && d)) return false;", "side = u ? 1 : -1; dist = MathMax(0.5 * rg, 1.5);"):
        assert line in sig, line
    hk = MIX[MIX.index("if(m_s[i].kind == MIX_WILL)                               // A434: bailout"):]
    hk = hk[:hk.index("datetime opened = (datetime)PositionGetInteger(POSITION_TIME);")]
    for line in ("bool bail = (wpos == 1) ? (wop > wen) : (wop + (wtk.ask - wtk.bid) < wen);", "if(!bail && wk < 6) { m_s[i].exit_bar = dbar; continue; }", "if(wk < 1) { m_s[i].exit_bar = dbar; continue; }"):
        assert line in hk, line
    assert re.search(r"input double\s+inp_W_Williams\s*=\s*0\.0;", MIX) and "#define MIX_N 33" in MIX and "#define MIX_WILL  6" in MIX
    assert re.search(r'Def\(27, "Williams breakout",\s*PERIOD_M1,\s*MIX_WILL,\s*0,\s*1, 0,\s*inp_W_Williams\);', MIX)
    act = MIX[MIX.index("void Act(int i, datetime bar)"):MIX.index("void Housekeep()")]
    assert act.index("GateOk(why)") < act.index("if(m_s[i].kind == MIX_WILL)") and "SendMarket(i, bar, wside, wdist);" in act
    for f in PRESETS.glob("*.set"):
        kv = dict(l.split("=", 1) for l in f.read_text().splitlines() if "=" in l and not l.startswith(";"))
        # A434: only demo presets turn it on; A480: a firm preset may carry it (v1.2) only while it is log-only
        assert float(kv.get("inp_W_Williams", 0)) == 0.0 or f.name.startswith("Demo_") or kv.get("inp_DryRun") == "true", f.name


def test_williams_demo_preset_is_the_demo_check_plus_williams():
    kv = lambda n: dict(l.split("=", 1) for l in (PRESETS / n).read_text().splitlines() if "=" in l and not l.startswith(";"))
    a, b = kv("Demo_E8_10K_check.set"), kv("Demo_E8_10K_williams.set")
    assert set(b) - set(a) == {"inp_W_Williams"} and all(a[k] == b[k] for k in a) and b["inp_W_Williams"] == "1.0" and b["inp_DryRun"] == "false"
    assert "DEMO ACCOUNT ONLY" in (PRESETS / "Demo_E8_10K_williams.set").read_text().splitlines()[0]


def test_one_lower_timeframe_trade_at_a_time_in_the_ea_and_the_everything_demo_preset():
    import json
    import sys as _s
    _s.path.insert(0, str(ROOT / "research")); import all_tf_firms as A  # noqa: E402
    lb = MIX[MIX.index("bool LowerBusy()"):MIX.index("int Positions(int i)")]
    assert "bool low = (m_s[q].kind == MIX_DONCH && m_s[q].tf != PERIOD_H4) || m_s[q].kind == MIX_PULL || m_s[q].kind == MIX_EMT || m_s[q].kind == MIX_SMC || m_s[q].kind == MIX_VWF;" in lb and "if(low && Positions(q) > 0) return true;" in lb
    act = MIX[MIX.index("void Act(int i, datetime bar)"):MIX.index("void Housekeep()")]
    assert act.count("inp_MixLowerOneAtATime && ") == 5 and "if(inp_MixLowerOneAtATime && m_s[i].tf != PERIOD_H4 && LowerBusy()) return;" in act   # A463: + EMT; A491: + VWAP fail
    assert re.search(r"input bool\s+inp_MixLowerOneAtATime\s*=\s*false;", MIX)
    import pandas as pd
    t = pd.DataFrame(dict(strategy=["X 5min entry, H4 exit", "X 15min entry, H4 exit", "12h buy", "Donchian H1 (H4 trend, Asia/London)"],
                          t_in=pd.to_datetime(["2020-01-01 01:00", "2020-01-01 02:00", "2020-01-01 03:00", "2020-01-01 06:00"]),
                          t_out=pd.to_datetime(["2020-01-01 05:00", "2020-01-01 04:00", "2020-01-02 00:00", "2020-01-01 07:00"])))
    assert list(A.one_at_a_time(t).strategy) == ["X 5min entry, H4 exit", "12h buy", "Donchian H1 (H4 trend, Asia/London)"]
    kv = lambda n: dict(l.split("=", 1) for l in (PRESETS / n).read_text().splitlines() if "=" in l and not l.startswith(";"))
    b = kv("Demo_Everything_10K.set"); rep = json.loads((ROOT / "reports" / "all-tf-firms-2026-12-07.json").read_text())["pick"]
    assert rep["brain"] == "everything, one at a time" and float(b["inp_MixRiskPct"]) == rep["risk"] and b["inp_MixLowerOneAtATime"] == "true"
    assert [b[k] for k in ("inp_W_FreshLongH12", "inp_W_DonchH4", "inp_W_NewsDrift", "inp_W_Williams", "inp_W_DonchH1", "inp_W_DonchM30", "inp_W_PullM15", "inp_W_PullM5")] == ["1.0", "1.0", "1.0", "1.0", "0.5", "0.35", "0.25", "0.125"]
    assert b["inp_DryRun"] == "false" and b["inp_DailyProfitCapPct"] == "0.0" and "DEMO ACCOUNT ONLY" in (PRESETS / "Demo_Everything_10K.set").read_text().splitlines()[0]


def test_everything_100k_demo_is_the_10k_one_scaled_by_ten():
    kv = lambda n: dict(l.split("=", 1) for l in (PRESETS / n).read_text().splitlines() if "=" in l and not l.startswith(";"))
    a, b = kv("Demo_Everything_10K.set"), kv("Demo_Everything_100K.set")
    for k in ("inp_AccountSize", "inp_ProfitTarget", "inp_DailyLossLimit"):
        assert float(b[k]) == 10 * float(a[k])
    assert set(b) - set(a) == {"inp_MixMaxLot", "inp_LotHardCap"} and b["inp_MixMaxLot"] == "1.00" == b["inp_LotHardCap"]
    assert all(a[k] == b[k] for k in a if k not in ("inp_AccountSize", "inp_ProfitTarget", "inp_DailyLossLimit")) and b["inp_DryRun"] == "false"
    assert "$100,000" in (PRESETS / "Demo_Everything_100K.set").read_text().splitlines()[0]
