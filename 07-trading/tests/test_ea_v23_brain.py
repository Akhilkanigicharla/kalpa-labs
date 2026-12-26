"""A573 (v2.3): the exit brain in the EA gives the same scores as the tested Python model, defaults off, and the preset
is v2.2b plus only the brain switch. Parity vectors: tests/data/exit_brain_parity.json (from research/exit_brain_export.py)."""
import json
import math
import re
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
EX = EA / "EA_XAUUSD" / "Execution"
MODEL = (EX / "CExitBrainModel.mqh").read_text()
BRAIN = (EX / "CExitBrain.mqh").read_text()
LOCK = (EX / "CProfitLock.mqh").read_text()
PARITY = json.loads((Path(__file__).parent / "data" / "exit_brain_parity.json").read_text())


def _keys(name):
    return {l.split("=", 1)[0]: l.split("=", 1)[1] for l in (EA / "presets" / name).read_text().splitlines() if l and not l.startswith(";")}


def _trees():
    out = []
    for body in re.findall(r'^\s*"([^"]*)",?\s*$', MODEL, re.M):
        nodes, leaves = body.split("#")
        n = [tuple(float(v) for v in x.split("|")) for x in nodes.split(";")] if nodes else []
        out.append((n, [float(v) for v in leaves.split(";")]))
    return out


def _score(x):
    """Python mirror of CExitBrain::Score (LightGBM numerical splits)."""
    total = 0.0
    for nodes, leaves in _trees():
        if not nodes:
            total += leaves[0]; continue
        k = 0
        while k >= 0:
            f, thr, dl, mt, l, r = nodes[k]; v = x[int(f)]; nan = v is None
            if mt == 2 and nan:
                left = dl == 1
            else:
                v = 0.0 if nan else v
                left = (dl == 1) if (mt == 1 and abs(v) <= 1e-35) else v <= thr
            k = int(l) if left else int(r)
        total += leaves[~k]
    return total


def test_tree_count_matches_define():
    n = int(re.search(r"#define EB_NTREES (\d+)", MODEL).group(1))
    assert len(_trees()) == n > 0


def test_ea_scores_match_the_tested_model():
    assert len(PARITY) >= 20
    for p in PARITY:
        assert math.isclose(_score(p["x"]), p["raw"], rel_tol=1e-6, abs_tol=1e-6), p


def test_brain_defaults_off_and_preset_adds_only_the_switch():
    assert re.search(r"input int\s+inp_MixExitBrain\s*=\s*0;", BRAIN)
    a, b = _keys("Demo_v22b_akhil_10K.set"), _keys("Demo_v23_brain_10K.set")
    # A574: Akhil "until market close": holiday-eve cut 21:00 server, after the 20:45 server close
    assert {k: v for k, v in b.items() if a.get(k) != v} == {"inp_MixExitBrain": "1", "inp_HolidayCutHour": "21", "inp_MaxDailyTrades": "10"}


def test_rule_sets_match_the_replay():
    a = re.search(r"if\(which == 1\) \{([^}]*)\}", LOCK).group(1); b = re.search(r"if\(which == 0\) \{([^}]*)\}", LOCK).group(1)
    get = lambda s: dict(re.findall(r"p\.(\w+) = ([\d.]+);", s))  # noqa: E731
    assert get(a) == {"at": "0.5", "r": "0.05", "trail": "0.0", "s2at": "1.5", "s2r": "0.5", "s3at": "2.5", "s3r": "1.5",
                      "keep_from": "4.0", "keep_share": "0.6", "atr_from": "0.0", "atr_k": "0.0"}
    assert get(b)["at"] == "1.5" and get(b)["r"] == "0.5" and get(b)["s2at"] == "0.0" and get(b)["keep_from"] == "0.0"


def test_pick_is_kept_per_ticket_and_logged():
    assert 'StringFormat("kpb_%I64u", ticket)' in BRAIN and "exit brain: ticket" in BRAIN
    assert "CExitBrain::Pick(ticket, name, s, (datetime)PositionGetInteger(POSITION_TIME), open, r_px)" in LOCK


def test_features_only_use_bars_before_entry():
    assert "iClose(EA_SYMBOL, PERIOD_M1, s0 + 1)" in BRAIN and "s0 + 1 + ks[j]" in BRAIN
    assert "MODE_HIGH, 1440, s0 + 1" in BRAIN and "b = k15 + 1; b <= k15 + 14" in BRAIN
