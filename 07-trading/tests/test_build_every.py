"""A650: the second copy of the running bot takes its own numbers and files, and the build stops when a line it must change has moved."""
import importlib.util
from pathlib import Path

import pytest

P = Path(__file__).resolve().parents[1] / "ea" / "kalpa_everything" / "build_every.py"
S = importlib.util.spec_from_file_location("build_every", P); M = importlib.util.module_from_spec(S); S.loader.exec_module(M)


def test_preset_turns_every_setup_on_and_keeps_his_steps():
    v = dict(x.split("=", 1) for x in M.preset("; note\ninp_W_A=0.0\ninp_MixLockAtR=0.5\ninp_MixMLGate=true\n", ["inp_W_A", "inp_W_B"]).splitlines()[1:])
    assert v["inp_W_A"] == v["inp_W_B"] == "1.0" and v["inp_MixLockAtR"] == "0.5" and v["inp_MixMLGate"] == "false" and v["inp_MixMaxLot"] == "0.1" and v["inp_FinalBrain"] == "1" and v["inp_MagicNumber"] == "770600" and v["inp_NoLossClose"] == "1"


def test_the_build_stops_when_a_line_moved():
    with pytest.raises(AssertionError): M.once("nothing here", "mg < b + 64;", "x")
