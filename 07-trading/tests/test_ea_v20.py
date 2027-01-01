"""A562 (v2.0): the EA's desk rule is wired the way it was tested, and the v2.0 preset is v1.9 plus only the switch."""
import re
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
MIX = (EA / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
GATE = (EA / "EA_XAUUSD" / "Execution" / "CForecastGate.mqh").read_text()


def _keys(name):
    return {l.split("=", 1)[0]: l.split("=", 1)[1] for l in (EA / "presets" / name).read_text().splitlines() if l and not l.startswith(";")}


def test_v20_preset_is_v19_plus_the_desk_rule_only():
    v19, v20 = _keys("Demo_v19_wildgold_10K.set"), _keys("Demo_v20_desk_10K.set")
    extra = {k: v for k, v in v20.items() if k not in v19}
    assert extra == {"inp_FcGate": "true", "inp_FcSkip": "0.40", "inp_FcHalf": "0.45", "inp_FcMaxAgeMin": "150", "inp_TradeAlerts": "true"}
    assert all(v20[k] == v for k, v in v19.items())


def test_desk_rule_inputs_default_off_and_tested_cuts():
    assert re.search(r"input bool\s+inp_FcGate\s*=\s*false;", GATE)
    assert re.search(r"inp_FcSkip\s*=\s*0\.40;", GATE) and re.search(r"inp_FcHalf\s*=\s*0\.45;", GATE)
    assert '#include "CForecastGate.mqh"' in MIX


def test_every_lot_call_is_behind_the_desk_rule():
    body = MIX[MIX.index("bool Init()"):] + MIX[:MIX.index("double Lot(int i")]
    calls = [m.start() for m in re.finditer(r"= Lot\(i, ", MIX)]
    assert len(calls) == 7   # A602: grid dynamic lot
    for c in calls:
        before = MIX[max(0, c - 900):c]
        assert "FcPass(" in before, MIX[c - 200:c]
    assert "risk_usd *= m_fcMult; m_fcMult = 1.0;" in MIX and body


def test_every_order_and_close_can_alert():
    assert MIX.count("CForecastGate::TradeAlert(al)") == 7 and 'TradeAlert(StringFormat("trade closed:' in MIX
    assert re.search(r"input bool\s+inp_TradeAlerts\s*=\s*false;", GATE)


def test_gate_skips_halves_and_fails_open():
    assert "return 0.0;" in GATE and "return 0.5;" in GATE
    assert GATE.count("full size as v1.9") >= 2                                      # missing or stale file = v1.9
    assert 'FCG_FILE "kalpa_forecast.csv"' in GATE
