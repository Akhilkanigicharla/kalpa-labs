"""Road, ferry and rail tiles for the whole world, box by box, so it fits GitHub's free machines. roads_world.py <shard>/<of> <out> [w,s,e,n]
A box is 4 degrees with a 1 degree margin; boxes with no land are skipped. Shards take turns, so busy areas spread out."""
import gc
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ov  # noqa: E402
from roads_build import contract, split, write  # noqa: E402
from roads_extract import run  # noqa: E402

STEP, MARGIN = 4, 1.0


def boxes():
    """Boxes that hold land: read from the list of satellite cells (land_cells.txt, one N12E077 name per cell)."""
    out = {}
    with open(os.path.join(HERE, "land_cells.txt"), encoding="utf-8") as f:
        for ns, la, ew, lo in re.findall(r"([NS])(\d\d)([EW])(\d{3})", f.read()):
            x, y = int(lo) * (1 if ew == "E" else -1), int(la) * (1 if ns == "N" else -1)
            if -56 <= y < 76:
                k = (x // STEP * STEP, y // STEP * STEP)
                out[k] = out.get(k, 0) + 1
    return sorted(out, key=lambda k: (-out[k], k))


def one(box, out, footers):
    t = time.time()
    w, s, e, n = box
    segs = run([max(-180, w - MARGIN), s - MARGIN, min(180, e + MARGIN), n + MARGIN], None, footers=footers)
    for keep, size, tol, name in (({0, 1, 2, 3, 4, 5}, 1, 25, "l"), ({0, 1, 2, 5}, 4, 60, "m"), ({8}, 4, 40, "r")):
        write(contract(split(segs, keep)), size, tol, f"{out}/{name}", box)
        gc.collect()
    print("box", box, "done in", round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    shard, of = map(int, sys.argv[1].split("/"))
    todo = [tuple(map(float, sys.argv[3].split(",")))] if len(sys.argv) > 3 else [(x, y, x + STEP, y + STEP) for x, y in boxes()[shard::of]]
    feet = ov.footers("theme=transportation/type=segment/", "data/seg-footers")
    print(len(todo), "boxes", flush=True)
    for b in todo:
        one(b, sys.argv[2], feet)
