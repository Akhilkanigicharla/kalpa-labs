"""A601 (v2.11): Akhil, 1 Jan 2027: "Yes, put it on" / "Add everything too" (demo). Other gold bots (KalpaGold4) run
beside v2.9 on the same demo account, so the 2% open-risk cap must count every gold position and pending order of the
account, not only this bot's. Off by default (old presets unchanged); on in Demo_v31_capall_10K.set."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EA = ROOT / "07-trading" / "ea" / "phase5"
MIX = (EA / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
MIN = (EA / "EA_XAUUSD" / "Execution" / "CMinTrades.mqh").read_text()


def _sets(n):
    return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (EA / "presets" / n).read_text().splitlines() if "=" in l and not l.startswith(";")}


def test_input_off_by_default():
    assert re.search(r"input bool\s+inp_MixCapAll\s*=\s*false;", MIN)


def test_both_loops_skip_the_magic_filter_when_on():
    body = MIX[MIX.index("double OpenRisk()"):MIX.index("return risk;", MIX.index("double OpenRisk()"))]
    assert body.count("if(!inp_MixCapAll && (mg < Config.MagicNumber + MIX_MAGIC_OFFSET") == 2
    assert "mg >= Config.MagicNumber + MIX_MAGIC_OFFSET + MIX_N)) continue;" in body
    # an order or position with no stop still counts as 1% of equity (A336)
    assert body.count("ACCOUNT_EQUITY) * 0.01") == 2


def test_cap_still_checked_before_sending():
    assert "if(open + risk_usd > cap) return false;" in MIX


def test_v211_preset_is_v210_plus_capall():
    a, b = _sets("Demo_v30_grid_10K.set"), _sets("Demo_v31_capall_10K.set")
    assert b.pop("inp_MixCapAll") == "true" and b.pop("inp_GridDynLot") == "true"
    assert a == b
    assert float(b["inp_MixMaxOpenRiskPct"]) <= 2.0 if "inp_MixMaxOpenRiskPct" in b else True


def test_deploy_offers_the_preset():
    wf = (ROOT / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
    assert "Demo_v31_capall_10K.set" in wf


def test_grid_lot_is_dynamic_by_default():
    # A602: Sir, 1 Jan: "I don't said anywhere fixed lot I said dynamic lot"
    assert re.search(r"input bool\s+inp_GridDynLot\s*=\s*true;", MIN)
    g = MIX[MIX.index("void ActGrid("):MIX.index("void Act(int i")]
    assert "(inp_GridDynLot && (!FcPass(i, s) || (lt = Lot(i, dist, r_usd)) <= 0.0)) || !RoomFor(r_usd)" in g   # sizer first, then the cap
    assert "SendLimit(s > 0, lt," in g and "OrderAllowed(s, lt," in g
    lot = MIX[MIX.index("double Lot(int i"):MIX.index("return NormalizeDouble(lot, 2);")]
    assert "lot = MathMin(lot, inp_MixMaxLot);" in lot and "CSizeBrain::Mult" in lot
