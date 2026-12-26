"""A580 (v2.4): the EA's lot sizer gives the same scores as the tested Python model, defaults off, uses the exit brain's
setup codes, scales the lot once per new trade and the preset is v2.3 plus only the sizer switch.
Parity vectors: tests/data/size_brain_parity.json (from research/size_brain_export.py)."""
import json
import math
import re
from pathlib import Path

import test_ea_v23_brain as V23

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
EX = EA / "EA_XAUUSD" / "Execution"
MODEL = (EX / "CSizeBrainModel.mqh").read_text()
SIZER = (EX / "CSizeBrain.mqh").read_text()
MIX = (EX / "CMixEngine.mqh").read_text()
PARITY = json.loads((Path(__file__).parent / "data" / "size_brain_parity.json").read_text())


def _bodies():
    return re.findall(r'"([^"]*)"', MODEL.split("SZ_TREES[SZ_NTREES] = {", 1)[1].split("};", 1)[0])


def _score(x):
    saved = V23.MODEL
    try:
        V23.MODEL = "\n".join(f'   "{b}",' for b in _bodies())
        return V23._score(x)
    finally:
        V23.MODEL = saved


def test_tree_count_matches_define():
    n = int(re.search(r"#define SZ_NTREES (\d+)", MODEL).group(1))
    assert len(_bodies()) == n == 300


def test_ea_scores_match_the_tested_model():
    assert len(PARITY) >= 20
    for p in PARITY:
        assert math.isclose(_score(p["x"]), p["raw"], rel_tol=1e-6, abs_tol=1e-6), p


def test_setup_codes_match_the_exit_brain():
    sz = re.search(r'#define SZ_SETUPS "([^"]*)"', MODEL).group(1)
    eb = re.search(r'#define EB_SETUPS "([^"]*)"', V23.MODEL).group(1)
    assert sz == eb and "SZ_SETUPS != EB_SETUPS" in SIZER


def test_sizer_defaults_off_and_is_bounded():
    assert re.search(r"input int\s+inp_MixSizeBrain\s*=\s*0;", SIZER)
    assert "MathMin(2.0, inp_MixSizeUp)" in SIZER and "MathMax(0.25, MathMin(1.0, inp_MixSizeDown))" in SIZER
    assert "if(inp_MixSizeBrain != 1 || side == 0 || dist <= 0.0) return 1.0;" in SIZER


def test_lot_scaled_once_per_trade():
    assert "m_szSide = side; return CForecastGate::Pass" in MIX
    assert "risk_usd *= m_fcMult; m_fcMult = 1.0; risk_usd *= CSizeBrain::Mult(m_s[i].name, m_szSide, dist); m_szSide = 0;" in MIX


def test_preset_is_v23_plus_the_sizer_switch():
    a, b = V23._keys("Demo_v23_brain_10K.set"), V23._keys("Demo_v24_size_10K.set")
    assert {k: v for k, v in b.items() if a.get(k) != v} == {"inp_MixSizeBrain": "1"} and set(a) <= set(b)
