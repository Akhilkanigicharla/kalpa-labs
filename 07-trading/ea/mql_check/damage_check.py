"""A665: feeds deliberately damaged brain files to the bot's own reader (KalpaBrainFile.mqh), compiled so that one read past an array's end stops it.
Use: python3 damage_check.py <folder with kalpa_brain_lot.bin and kalpa_brain_half.bin> [path of an older KalpaBrainFile.mqh to show what it did]"""
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / "research"))
import brain_file as BF  # noqa: E402

MAIN = r"""
int main(int c, char** v) { bool lot = string(v[1]).find("lot") != string::npos; Arr<string> n = lot ? Arr<string>(FB_NAMES) : Arr<string>(HF_NAMES); int m = lot ? 1 : 10; CBrainFile b; b.Load(v[1], n, m); printf("%s\n", b.on ? "taken" : b.why.c_str()); fflush(stdout); if(!b.on) return 0;
  unsigned s = 7; double sum = 0; for(int k = 0; k < 300; k++) { Arr<double> x; ArrayResize(x, ArraySize(n)); for(int i = 0; i < ArraySize(n); i++) { s = s * 1103515245u + 12345u; double u = (s >> 8) / 16777216.0 - 0.5; x[i] = s % 11 == 0 ? -1e300 : u * (s % 7 == 0 ? 1000 : s % 3 == 0 ? 20 : 1); } for(int j = 0; j < m; j++) sum += b.Score(j, x); } printf("answers fine %d\n", std::isfinite(sum)); }"""


def build(reader, out):
    src = (HERE / "reader_check.py").read_text(encoding="utf-8").split('print(body + r"""')[0].replace('(EA / "kalpa_gold4/KalpaBrainFile.mqh")', f'Path({str(reader)!r})').replace("Path(__file__).resolve().parent.parent", f"Path({str(HERE.parent)!r})")
    g = {"__name__": "damage"}; exec(compile(src, "reader", "exec"), g); cpp = out.with_suffix(".cpp"); cpp.write_text(g["body"] + MAIN); subprocess.run(["g++", "-O1", "-std=c++17", "-w", "-I.", "-D_GLIBCXX_ASSERTIONS", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-o", str(out), str(cpp)], check=True, cwd=HERE)


def spots(b):
    """Where each table starts, in bytes."""
    h = struct.unpack("<9i", b[:36]); n = h[3] * h[4]; at = 44; s = {}
    for k, d in BF.KEYS: c = {"NODE0": n + 1, "LEAF0": n, "LEAF": h[6]}.get(k, h[5]); s[k] = (at, c, int(d[1])); at += c * int(d[1])
    return s, at + 8 * 3 * (h[2] + h[3]) + 4


def damaged(b, rng, many):
    """(what was done, the bytes, must it be refused). 'sealed' = the seal was made again after the damage, so only the other checks can find it."""
    s, end = spots(b); body = b[:end]; put = lambda k, i, v: body[:s[k][0] + i * s[k][2]] + struct.pack("<d" if s[k][2] == 8 else "<i", v) + body[s[k][0] + (i + 1) * s[k][2]:]; again = lambda x: x + BF.seal(x)  # noqa: E731
    yield "untouched", b, False; yield "no seal, as the first files", body, True; yield "empty", b"", True; yield "half the file", b[:len(b) // 8 * 4], True; yield "last 4 bytes gone", b[:-4], True; yield "16 bytes too many", b + bytes(16), True; yield "half the file, sealed", again(b[:len(b) // 8 * 4]), True
    for k, i, v, w in (("LEFT", 5, 10 ** 9, "link far past the end"), ("RIGHT", 5, 0, "link back to the root, goes round for ever"), ("LEFT", 5, -10 ** 9, "leaf far past the end"), ("LEFT", 5, -2 ** 31, "the lowest number there is"), ("NODE0", 3, -7, "tree starts before the file"), ("NODE0", 3, 10 ** 9, "tree starts past the end"), ("LEAF0", 3, 10 ** 9, "leaves start past the end"), ("LEAF0", 3, -5, "leaves start before the file"), ("FEAT", 5, 5000, "asks for an input that isn't there"), ("MISS", 5, 99, "unknown rule for a missing value"), ("THR", 5, float("nan"), "a limit that is no number"), ("LEAF", 5, float("inf"), "an answer without end")):
        x = put(k, i, v); yield w, x + b[end:], True; yield w + ", sealed", again(x), True
    for j in range(many):
        i = int(rng.integers(0, len(b))); x = bytearray(b); x[i] ^= 1 << int(rng.integers(0, 8)); yield f"one bit turned, {j}", bytes(x), True
    for j in range(many):                       # the seal fits again: taken or refused, but never a read past the end
        k = ("LEFT", "RIGHT", "NODE0", "LEAF0", "FEAT", "MISS")[j % 6]; i = int(rng.integers(0, s[k][1])); v = int(rng.integers(-2 ** 31, 2 ** 31)) if j % 2 else struct.unpack("<i", body[s[k][0] + 4 * i:s[k][0] + 4 * i + 4])[0] + int(rng.integers(1, 9)); yield f"a wrong number in {k}, sealed, {j}", again(put(k, i, v)), None


def main():
    src = Path(sys.argv[1]); reader = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "kalpa_gold4/KalpaBrainFile.mqh"; rng = np.random.default_rng(665); bad = 0
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "reader"; build(reader, exe)
        for name in ("kalpa_brain_lot.bin", "kalpa_brain_half.bin"):
            b = (src / name).read_bytes(); s, end = spots(b); b = b if len(b) > end else b + BF.seal(b); seen = dict(refused=0, taken=0, crashed=0, wrong=0)
            for what, x, refuse in damaged(b, rng, 60):
                (Path(d) / name).write_bytes(x)
                try: r = subprocess.run([exe, name], capture_output=True, text=True, timeout=20, env=os.environ | {"KALPA_FILES": d}); out, code = r.stdout.split("\n")[0], r.returncode
                except subprocess.TimeoutExpired: out, code = "went round for ever", 1
                took = out == "taken"; wrong = code != 0 or (refuse is not None and took == refuse); seen["crashed" if code else "taken" if took else "refused"] += 1; seen["wrong"] += wrong
                if wrong or not what[-1].isdigit(): print(f"DAMAGE | {name} | {what} | {out or 'stopped while reading'}{' | CRASH' if code else ''}{' | WRONG' if wrong else ''}")
            print(f"DAMAGE TOTAL | {name} | {seen}"); bad += seen["wrong"]
    sys.exit(bad > 0)


if __name__ == "__main__": main()
