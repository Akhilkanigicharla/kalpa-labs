"""A661: a brain as one file the bot reads at the weekend (ea/kalpa_gold4/KalpaBrainFile.mqh), so a new brain needs no new install. The same trees and the same reading rule as Gold4Trees.mqh and HalfTrees.mqh.
Layout, little endian: int32 mark, version, inputs, models, trees a model, splits, leaves, name hash, alarm; int64 made for (the Monday, seconds); int32 arrays node0, leaf0, feat; float64 thr; int32 left, right, miss; float64 leaf; then 3 rows of inputs and the answers of every model for them, which the bot works out itself before it trusts the file; int32 mark; A665: int32 seal over all words before it, int32 mark."""
from __future__ import annotations

import re
import struct
from pathlib import Path

import numpy as np

import fb_export as X

MARK, VERSION, NA = 0x4B415031, 1, -1e300; KEYS = (("NODE0", "i4"), ("LEAF0", "i4"), ("FEAT", "i4"), ("THR", "f8"), ("LEFT", "i4"), ("RIGHT", "i4"), ("MISS", "i4"), ("LEAF", "f8"))


def name_hash(names):
    h = 2166136261
    for c in "|".join(names).encode(): h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    return h - (1 << 32) if h >= 1 << 31 else h


def from_text(t, tag="FB_"):
    """The number tables of a Gold4Model.mqh or HalfModel.mqh."""
    row = lambda k: re.search(rf"const \w+ {tag}{k}\[\] = \{{(.*?)\}};", t, re.S)[1]; q = {k: np.array([float(v) for v in row(k).replace("\n", "").split(",")]).astype(f) for k, f in KEYS}; trees = int(re.search(rf"#define {tag}NTREES (\d+)", t)[1]); return q | dict(names=re.findall(r'"([^"]+)"', row("NAMES")), trees=trees, models=(len(q["NODE0"]) - 1) // trees)  # noqa: E731


def from_mqh(path, tag): return from_text(Path(path).read_text(encoding="utf-8"), tag)


def pack(boosters, names): return from_text("\n".join(X.lines(boosters, names, ["x"], {}, "packed")))


def score(q, x):
    """Every model's answer for rows x, by the bot's own rule: a missing value goes the learned way, or counts as 0 where none was learned."""
    x = np.asarray(x, float); na = ~np.isfinite(x) | (x <= -1e299); v0 = np.where(na, 0.0, x); out = np.zeros((len(x), q["models"])); r = np.arange(len(x))
    for t in range(q["models"] * q["trees"]):
        n0 = q["NODE0"][t]; node = np.full(len(x), -1 if q["NODE0"][t + 1] == n0 else 0)
        while (go := node >= 0).any():
            i = r[go]; k = n0 + node[go]; f = q["FEAT"][k]; kind, dl = q["MISS"][k] // 2, q["MISS"][k] % 2 == 1; v, m = v0[i, f], na[i, f]; left = np.where(m & (kind == 2), dl, np.where((kind == 1) & (np.abs(v) <= 1e-35), dl, v <= q["THR"][k])); node[i] = np.where(left, q["LEFT"][k], q["RIGHT"][k])
        out[:, t // q["trees"]] += q["LEAF"][q["LEAF0"][t] - node - 1]
    return out


def seal(b):
    """One number over every 4 bytes; a change of any one of them changes it."""
    h = 2166136261
    for w in np.frombuffer(b, "<u4").tolist(): h = ((h ^ w) * 16777619) & 0xFFFFFFFF
    return struct.pack("<I", h) + struct.pack("<i", MARK)


def sound(q):
    """Every tree keeps to its own splits and leaves and a link only goes forward: the same check as Sound in the bot."""
    a, b = q["NODE0"][:-1], q["NODE0"][1:]; la, lb = q["LEAF0"], np.append(q["LEAF0"][1:], len(q["LEAF"])); n = b - a
    if a[0] != 0 or b[-1] != len(q["FEAT"]) or la[0] != 0 or (n < 0).any() or (lb - la != n + 1).any() or not np.isfinite(q["LEAF"]).all() or not np.isfinite(q["THR"]).all() or q["MISS"].min() < 0 or q["MISS"].max() > 5: return False
    t = np.repeat(np.arange(len(n)), n); me = np.arange(len(t)) - a[t]; return all(np.where(c >= 0, (c > me) & (c < n[t]), -(c.astype(np.int64) + 1) < n[t] + 1).all() for c in (q["LEFT"], q["RIGHT"]))


def answers(s):
    """Five chances and five results -> the two numbers the half-hour bot looks at."""
    return np.column_stack([(1 / (1 + np.exp(-s[:, :5]))).mean(1), s[:, 5:10].mean(1)])


def cuts(path):
    t = Path(path).read_text(); g = lambda k: [float(v) for v in re.search(rf"{k}\[\]\s*= \{{([^}}]+)\}}", t)[1].split(",")]; return {int(a): z for a, *z in zip(g("HF_ASKED"), g("HF_CUT"), g("HF_LOW"), g("HF_HIGH"))}  # noqa: E731


def write(path, q, names, rows, monday, alarm=False):
    assert list(q["names"]) == list(names), "the inputs are not the ones this brain learned"; rows = np.where(np.isfinite(rows), rows, NA)[:3]; assert rows.shape == (3, len(names)) and sound(q), "a tree's links make no sense"
    with open(path, "wb") as f:
        f.write(struct.pack("<9i", MARK, VERSION, len(names), q["models"], q["trees"], len(q["FEAT"]), len(q["LEAF"]), name_hash(names), int(alarm)) + struct.pack("<q", int(monday)))
        for k, d in KEYS: f.write(q[k].astype("<" + d).tobytes())
        f.write(rows.astype("<f8").tobytes() + score(q, rows).astype("<f8").tobytes() + struct.pack("<i", MARK))
    b = Path(path).read_bytes(); Path(path).write_bytes(b + seal(b))


def read(path, names=None):
    b = Path(path).read_bytes(); h = struct.unpack("<9i", b[:36]); assert h[0] == MARK and h[1] == VERSION and struct.unpack("<i", b[-4:])[0] == MARK, "not a brain file"; at = 44; q = dict(models=h[3], trees=h[4], hash=h[7], alarm=bool(h[8]), monday=struct.unpack("<q", b[36:44])[0]); size = dict(NODE0=h[3] * h[4] + 1, LEAF0=h[3] * h[4], LEAF=h[6])
    for k, d in KEYS: n = size.get(k, h[5]); q[k] = np.frombuffer(b, "<" + d, n, at); at += q[k].nbytes
    x = np.frombuffer(b, "<f8", 3 * h[2], at).reshape(3, h[2]); y = np.frombuffer(b, "<f8", 3 * h[3], at + x.nbytes).reshape(3, h[3]); assert np.abs(score(q, x) - y).max() < 1e-9, "the file's own check rows don't come out"; assert sound(q), "a tree's links make no sense"; end = at + x.nbytes + y.nbytes + 4; assert len(b) == end or b[end:] == seal(b[:end]), "damaged"; return q | dict(names=names, rows=x)
