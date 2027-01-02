"""Overture place names for the whole world into one Parquet file. places_fetch.py <out.parquet>   Then: places_build.py."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ov  # noqa: E402

COLS = ["id", "subtype", "class", "names", "country", "population", "geometry", "local_type", "region"]

if __name__ == "__main__":
    parts = []
    for key, meta in ov.footers("theme=divisions/type=division/", "data/div-footers"):
        with ThreadPoolExecutor(12) as ex:
            parts += ex.map(lambda g, k=key, m=meta: ov.read_group(k, m, g, COLS), range(meta.num_row_groups))
    table = pa.concat_tables(parts)
    pq.write_table(table, sys.argv[1])
    print(table.num_rows, "divisions")
