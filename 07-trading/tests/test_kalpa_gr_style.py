"""A512: the MT5 build of the Gold Reaper rebuild carries exactly the filter and rules the research tested."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EA = (ROOT / "ea" / "kalpa_gr_style" / "KalpaGRStyle.mq5").read_text()
REP = json.loads((ROOT / "reports" / "final-bot-2026-12-19.json").read_text())


def arr(name):
    m = re.search(name + r"\[14\]\s*=\s*\{([^}]*)\}", EA)
    return [float(x) for x in m.group(1).split(",")]


def num(name):
    return float(re.search(name + r"\s*=\s*(-?[0-9.]+)", EA).group(1))


def test_filter_constants_match_report():
    f = REP["filter"]
    for ea_name, key in (("F_MEAN", "mean"), ("F_SCALE", "scale"), ("F_COEF", "coef")):
        assert [round(x, 6) for x in arr(ea_name)] == [round(float(x), 6) for x in f[key]]
    assert round(num("F_INTERCEPT"), 6) == round(float(f["intercept"]), 6)
    assert round(num("F_THRESHOLD"), 6) == round(float(f["threshold"]), 6)


def test_rules_match_research():
    r = REP["rebuild_rules"]
    assert num("InpInsideBp") == r["inside_bp"] and num("InpTpPct") == r["tp_pct"]
    assert num("InpSlPct") == r["sl_pct"] and num("InpTrigPct") == r["trig_pct"]
    assert "{48, 96, 30, 2, 5, 10, 20}" in EA


def test_demo_only_by_default():
    assert re.search(r"input bool\s+InpDemoOnly\s*=\s*true", EA)
    assert "ACCOUNT_TRADE_MODE_REAL" in EA
