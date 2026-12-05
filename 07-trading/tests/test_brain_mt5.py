"""A394: the quant brain that ships inside the EA: the generated MQL5 arrays reproduce the trained model,
the inputs look back only, and the EA code and preset are wired as designed."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_mt5 as B  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()


def test_generated_mqh_reproduces_the_trained_models_scores():
    v = json.loads(B.VEC.read_text()); a = B.read_mqh()
    assert v["features"] == B.FEATURES and len(v["x"]) == 40
    got = [B.score_ref(a, x) for x in v["x"]]
    assert np.allclose(got, v["score"], rtol=0, atol=1e-12)
    assert 0.3 < min(got) < max(got) < 0.7                          # sane probabilities, not all the same
    assert len(set(round(g, 6) for g in got)) > 20


def test_generated_arrays_are_well_formed():
    a = B.read_mqh(); n = len(a["feat"])
    assert len(a["root"]) == 60 and n < 2000 and all(len(a[k]) == n for k in ("thr", "left", "right", "val"))
    for k in range(n):
        if a["feat"][k] >= 0:
            assert a["feat"][k] < len(B.FEATURES) and k < a["left"][k] < n and k < a["right"][k] < n      # children come later: no loops
    mqh = B.MQH.read_text()
    assert "#define BRAIN_INPUTS 15" in mqh and "k = (x[BRAIN_FEAT[k]] <= BRAIN_THR[k]) ? BRAIN_LEFT[k] : BRAIN_RIGHT[k];" in mqh
    assert "return 1.0 / (1.0 + MathExp(-s));" in mqh


def _frame(n=400, seed=3):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0, 3, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + rng.random(n), low=np.minimum(o, c) - rng.random(n), close=c),
                        index=pd.date_range("2026-01-05", periods=n, freq="1h"))


def test_inputs_use_only_bars_up_to_the_setup_bar():
    d = _frame(); zk = np.array([50, 150, 300]); top = d.close.values[zk] - 2.0; stop = top - 6.0
    a = B.inputs(d, zk, top, stop, "1h", "fresh_v", "long")
    d2 = d.copy(); d2.iloc[301:] = d2.iloc[301:] * 1.3
    b = B.inputs(d2, zk, top, stop, "1h", "fresh_v", "long")
    assert np.isnan(a[0]).all() and np.allclose(a[1:], b[1:]) and not np.isnan(a[1:]).any()      # k < 100: no score
    assert a[1, 0] == 60.0 and a[1, 1] == 0.0 and a[1, 2] == 1.0
    when = d.index[150] + pd.Timedelta("1h"); assert a[1, 3] == when.hour and a[1, 4] == when.dayofweek
    assert abs(a[1, 14] - 6.0 / top[1]) < 1e-12 and B.inputs(d, zk, top, stop, "1h", "qm", "short")[1, 1:3].tolist() == [1.0, -1.0]


def test_ea_computes_the_same_15_inputs_in_the_same_order():
    body = MIX[MIX.index("double BrainScoreOf("):MIX.index("void Act(int i, datetime bar)")]
    names = re.findall(r"x\[(\d+)\]\s*=.*?//\s*(\w+)", body)
    assert [n for _, n in names] == B.FEATURES and [int(i) for i, _ in names] == list(range(15))
    for piece in ("if(k < 100) return -1.0;", "for(int j = k - 99; j <= k; j++)", "if(j >= k - 13) tr14 += t;", "(2.0 / 51.0) * b.c[j]",
                  "for(int j = k - 49; j <= k; j++)", "TimeToStruct(bar + PeriodSeconds(m_s[i].tf), dt);", "(dt.day_of_week + 6) % 7", "return BrainScore(x);"):
        assert piece in body, piece


def test_brain_is_off_by_default_and_gates_only_limit_orders():
    assert "input double   inp_BrainMin          = 0.0;" in MIX and '#include "CBrainModel.mqh"' in MIX
    act = MIX[MIX.index("void Act(int i, datetime bar)"):]
    assert act.index("if(!got) return;") < act.index("if(inp_BrainMin > 0.0)") < act.index("double rr_t =")
    assert "skipped by brain: score" in act and "passed brain: score" in act
    defs = re.findall(r'Def\(\d+,\s*"([^"]+)",\s*PERIOD_(\w+),\s*MIX_(\w+),\s*(-?\d)', MIX)
    limit = {(("fresh_v" if k == "FRESH" else "qm"), ("long" if s == "1" else "short"), tf[1:] + "h") for _, tf, k, s in defs if k != "EMA9"}
    assert limit == set(B.STREAMS) and len(B.STREAMS) == 11


def test_brain_preset_turns_on_the_11_streams_with_the_models_cut_off():
    kv = dict(l.split("=", 1) for l in (ROOT / "ea" / "phase5" / "presets" / "Demo_Brain_10K.set").read_text().splitlines() if "=" in l and not l.startswith(";"))
    cut = json.loads(B.VEC.read_text())["cut"]
    assert float(kv["inp_BrainMin"]) == cut and kv["inp_MixTargetR"] == "1.0" and kv["inp_MixMaxLot"] == "0.01" and kv["inp_DryRun"] == "false"
    on = [k for k, v in kv.items() if k.startswith("inp_W_") and float(v) > 0]
    assert len(on) == 11 and not any("Ema9" in k for k in on) and float(kv["inp_MainWeight"]) == 0.0
    assert f"{cut:.4f}" in B.MQH.read_text()
