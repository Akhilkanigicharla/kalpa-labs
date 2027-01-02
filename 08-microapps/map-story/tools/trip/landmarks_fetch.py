"""Islands, mountains, national parks, lakes and other places people travel to that are not towns, from Overture's base theme
(OpenStreetMap, ODbL): Santorini, Mount Fuji, Grand Canyon. landmarks_fetch.py <out.parquet>   Then: places_build.py."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ov  # noqa: E402

LANGS = 4  # a place named in this many languages is one that travellers look for; it also ranks it
SIGHTS = {"island", "archipelago", "national_park", "volcano", "mountain_range", "valley", "reef", "waterfall", "desert", "glacier"}  # these pass with two
SKIP = {"tree", "tree_row", "stream", "river", "canal", "drain", "ditch", "school", "university", "college", "hospital", "residential", "cemetery"}


def known(r):
    return r["class"] not in SKIP and len(r["names"]["common"] or []) >= (2 if r["class"] in SIGHTS else LANGS)


def famous(kind, meta_of, group):
    """The well-known rows of one row group: names and class first, and the boxes only when there are any."""
    key, meta = meta_of
    head = ov.read_group(key, meta, group, ["names", "class", "wikidata"]).to_pylist()
    keep = [i for i, r in enumerate(head) if r["wikidata"] and r["names"] and known(r)]
    if not keep:
        return []
    box = ov.read_group(key, meta, group, ["bbox"]).column("bbox").take(keep).to_pylist()
    return [{"kind": kind, "class": head[i]["class"], "wikidata": head[i]["wikidata"], "names": head[i]["names"], **b} for i, b in zip(keep, box)]


def main(out):
    best = {}
    for kind in ("land", "land_use", "water"):
        for meta_of in ov.footers(f"theme=base/type={kind}/", f"data/{kind}-footers"):
            with ThreadPoolExecutor(12) as ex:
                for rows in ex.map(lambda g, m=meta_of, k=kind: famous(k, m, g), range(meta_of[1].num_row_groups)):
                    for r in rows:  # one place can be cut into many pieces: keep the biggest
                        size = (r["xmax"] - r["xmin"]) * (r["ymax"] - r["ymin"])
                        if size >= best.get(r["wikidata"], (-1, None))[0]:
                            best[r["wikidata"]] = (size, r)
        print(kind, len(best), "well-known places so far", flush=True)
    pq.write_table(pa.Table.from_pylist([r for _, r in best.values()]), out)


if __name__ == "__main__":
    main(sys.argv[1])
