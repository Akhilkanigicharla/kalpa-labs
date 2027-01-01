"""A661: prints a small C++ program that reads the weekend's brain files with the bot's own reader (KalpaBrainFile.mqh) and says whether it takes them."""
import re
from pathlib import Path

import to_cpp as T

EA = Path(__file__).resolve().parent.parent
t = (EA / "kalpa_gold4/KalpaBrainFile.mqh").read_text(encoding="utf-8")
names = lambda p, tag: re.search(rf"const string {tag}NAMES\[\] = \{{.*?\}};", (EA / p).read_text(encoding="utf-8"), re.S)[0]  # noqa: E731
body = T.convert(t + names("kalpa_gold4/Gold4Model.mqh", "FB_") + "\n" + names("kalpa_half/HalfModel.mqh", "HF_") + "\nbool Unused(int a)\n  {\n   return a > 0;\n  }\n", {}).replace('#include "main.inc"', "")
print(body + r"""
int main() { int bad = 0; struct { const char* f; Arr<string> n; int m; } q[2] = {{"kalpa_brain_lot.bin", FB_NAMES, 1}, {"kalpa_brain_half.bin", HF_NAMES, 10}};
  for(auto& z : q) { CBrainFile b; b.Load(z.f, z.n, z.m); printf("BOT READER | %s | %s%s\n", z.f, b.on ? "taken" : ("NOT taken: " + b.why).c_str(), b.alarm ? ", drift alarm on" : ""); bad += !b.on; } return bad; }""")
