"""Satellite pictures for the whole world, zoom 7 to 10. sat_world.py <shard>/<of> <out> [how many zoom 7 squares]
Works one zoom 7 square at a time (64 pictures at zoom 10, then the coarser ones above them), so every parent has all its
children, and throws away source files it no longer needs, so it fits the 14 GB disk of a free GitHub machine."""
import glob
import math
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("S2", "data/s2_8")
os.environ.setdefault("S2N", "1500")
import s2_fetch  # noqa: E402
import sat_build  # noqa: E402

KEEP = 260  # source cells kept on disk, about 18 MB each


def squares():
    """Zoom 7 squares that touch land people live on or visit (not the polar ice), in bands so neighbours share source files."""
    out, n = set(), 128
    with open(os.path.join(HERE, "land_cells.txt"), encoding="utf-8") as f:
        for ns, la, ew, lo in re.findall(r"([NS])(\d\d)([EW])(\d{3})", f.read()):
            x, y = int(lo) * (1 if ew == "E" else -1), int(la) * (1 if ns == "N" else -1)
            if not -56 <= y < 74:
                continue
            row = [(1 - math.asinh(math.tan(math.radians(v))) / math.pi) / 2 * n for v in (y + 1 - 1e-6, y)]
            for i in range(int((x + 180) / 360 * n), min(n - 1, int((x + 1 - 1e-6 + 180) / 360 * n)) + 1):
                out.update((i, j) for j in range(int(row[0]), int(row[1]) + 1))
    return sorted(out, key=lambda q: (q[1] // 3, q[0] if q[1] // 3 % 2 else -q[0], q[1]))


def cells(x, y, pad=0.15):
    lon = lambda i: i / 128 * 360 - 180  # noqa: E731
    lat = lambda j: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * j / 128))))  # noqa: E731
    return [(a, b) for a in range(math.floor(lon(x) - pad), math.floor(lon(x + 1) + pad) + 1) for b in range(math.floor(lat(y + 1) - pad), math.floor(lat(y) + pad) + 1) if -180 <= a < 180]


def fetch(c):
    for k in range(5):
        try:
            return s2_fetch.one((*c, 8, "data/s2_8"))
        except Exception as e:  # noqa: BLE001  a slow storage server: wait and ask again
            if k == 4:
                raise RuntimeError(f"cell {c} did not load: {e}") from e
            time.sleep(3 * (k + 1))


def parents(a):
    from PIL import Image
    out, z, x, y = a
    c = Image.new("RGB", (1024, 1024))
    for i in (0, 1):
        for j in (0, 1):
            c.paste(Image.open(f"{out}/{z + 1}/{2 * x + i}/{2 * y + j}.webp"), (i * 512, j * 512))
    os.makedirs(f"{out}/{z}/{x}", exist_ok=True)
    c.resize((512, 512), Image.LANCZOS).save(f"{out}/{z}/{x}/{y}.webp", quality=82, method=4)


def main(shard, of, out, limit=None):
    os.makedirs("data/s2_8", exist_ok=True)
    all_ = squares()
    size = math.ceil(len(all_) / of)
    todo, t = all_[shard * size:(shard + 1) * size][:limit], time.time()
    print(len(todo), "of", len(all_), "squares", flush=True)
    with ProcessPoolExecutor(os.cpu_count()) as cpu, ThreadPoolExecutor(16) as net:
        for n, (x, y) in enumerate(todo):
            list(net.map(fetch, cells(x, y)))
            list(cpu.map(sat_build.job, [(10, 8 * x + i, 8 * y + j, out) for i in range(8) for j in range(8)], chunksize=4))
            for z in (9, 8, 7):
                k = 2 ** (z - 7)
                list(cpu.map(parents, [(out, z, k * x + i, k * y + j) for i in range(k) for j in range(k)]))
            old = sorted(glob.glob("data/s2_8/*.npy"), key=os.path.getmtime)
            need = {f"data/s2_8/{s2_fetch.name(*c)}.npy" for c in (cells(*todo[n + 1]) if n + 1 < len(todo) else [])}
            for p in old[:max(0, len(old) - KEEP)]:
                if p not in need:
                    os.remove(p)
            if n % 10 == 0:
                print(n, len(old), "cells", round(time.time() - t), "s", flush=True)
    print("done", len(todo), "squares in", round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    a, b = map(int, sys.argv[1].split("/"))
    main(a, b, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
