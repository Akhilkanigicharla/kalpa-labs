"""Build assets/features.json: named lakes, seas, straits, bays, canals, mountains, islands and other natural features, so a
video can pin "Gatun Lake" or "Strait of Gibraltar" by name instead of a guessed spot (2 Jan 2027: a test video put a
Gatun Lake pin 30 km off because the map had no such lake and the writing model typed its own coordinates).

Source: Natural Earth 10m (naturalearthdata.com), which is in the public domain ("You may use the data in any manner, including
modifying the content and design, electronic dissemination, and offset printing"; naturalearthdata.com/about/terms-of-use),
so it can be sold inside the skill and used for paid videos. Files read (GeoJSON from github.com/nvkelso/natural-earth-vector):
  ne_10m_lakes, ne_10m_geography_marine_polys, ne_10m_geography_regions_points,
  ne_10m_geography_regions_elevation_points, ne_10m_geography_regions_polys, ne_10m_rivers_lake_centerlines (canals only).
Each feature keeps one point inside it (where its pin goes) and its box (for a view of it), rounded to 0.01 degrees.
Usage: python3 -I build_features.py <folder with those files> <out features.json>
"""
import json
import os
import re
import sys

LAKE_WORDS = ("lake", "lago", "lac", "lagoa", "ozero", "laguna")


def rings_of(geom):
    t, c = geom["type"], geom["coordinates"]
    if t == "Polygon":
        return [c[0]]
    if t == "MultiPolygon":
        return [p[0] for p in c]
    if t == "LineString":
        return [c]
    if t == "MultiLineString":
        return list(c)
    return []


def ring_area(r):
    return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2


def inside(x, y, r):
    hit = False
    for i in range(len(r) - 1):
        (x1, y1), (x2, y2) = r[i], r[i + 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def edge_dist(x, y, r):
    best = 1e9
    for i in range(len(r) - 1):
        (x1, y1), (x2, y2) = r[i], r[i + 1]
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1e-12)))
        best = min(best, ((x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2) ** 0.5)
    return best


MIN_OUTLINE = 0.004   # square degrees, about 45 km2 at the equator: Gatun Lake (about 425 km2) is drawn


def rdp_ring(pts, eps):
    """Ramer-Douglas-Peucker on a ring, first point kept."""
    if len(pts) < 4:
        return pts
    def go(a, b):
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = (dx * dx + dy * dy) ** 0.5 or 1e-12
        far, idx = 0.0, None
        for i in range(a + 1, b):
            d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / n
            if d > far:
                far, idx = d, i
        if idx is not None and far > eps:
            return go(a, idx)[:-1] + go(idx, b)
        return [pts[a], pts[b]]
    mid = len(pts) // 2
    return go(0, mid)[:-1] + go(mid, len(pts) - 1)


def inner_point(r):
    """A point well inside the ring: the grid point farthest from its edges (a coarse pole of inaccessibility)."""
    xs, ys = [p[0] for p in r], [p[1] for p in r]
    w, s, e, n = min(xs), min(ys), max(xs), max(ys)
    step = max(e - w, n - s) / 24 or 0.01
    best, pt = -1.0, None
    y = s + step / 2
    while y < n:
        x = w + step / 2
        while x < e:
            if inside(x, y, r):
                d = edge_dist(x, y, r)
                if d > best:
                    best, pt = d, (x, y)
            x += step
        y += step
    return pt or ((w + e) / 2, (s + n) / 2)


def names(p, *keys):
    out = []
    for k in keys:
        v = p.get(k) or p.get(k.upper())
        if isinstance(v, str):
            out += [x.strip() for x in re.split(r"[|;]", v) if x.strip()]
    return list(dict.fromkeys(out))


def lake_names(ns):
    """Gatun Lake, Lake Gatun and Lago Gatun all find the same lake."""
    out = list(ns)
    for n in ns:
        words = n.split()
        core = " ".join(w for w in words if w.lower() not in LAKE_WORDS)
        if core:
            out += [f"{core} Lake", f"Lake {core}"]
    return list(dict.fromkeys(out))


def feature(p, geom, kind, ns, point=None):
    rings = rings_of(geom) if geom else []
    if rings:
        xs = [c[0] for r in rings for c in r]
        ys = [c[1] for r in rings for c in r]
        box = [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]
        if point is None:
            big = max(rings, key=lambda r: ring_area(r) if len(r) > 3 else 0)
            point = inner_point(big) if geom["type"].endswith("Polygon") else big[len(big) // 2]
    else:
        box = None
    f = {"n": ns[0], "k": kind, "x": round(point[0], 3), "y": round(point[1], 3)}
    if ns[1:]:
        f["a"] = ns[1:]
    if box:
        f["b"] = box
    return f


def on_land(x, y, land):
    return any(w <= x <= e and s <= y <= n and inside(x, y, r) for (w, s, e, n), r in land)


def land_rings(world_path):
    """Country outlines from the skill's own world.json (Natural Earth), to keep a sea's pin off the land."""
    d = json.load(open(world_path, encoding="utf-8"))
    q, out = d["q"], []
    for c in d["countries"]:
        for flat in c["rings"]:
            r = [(flat[i] / q, flat[i + 1] / q) for i in range(0, len(flat), 2)]
            if len(r) > 3:
                xs, ys = [p[0] for p in r], [p[1] for p in r]
                out.append(((min(xs), min(ys), max(xs), max(ys)), r + [r[0]]))
    return out


def sea_point(f, land):
    """Natural Earth cuts some straits and bays into slivers, so a sliver's middle can sit on a cape (the Strait of
    Gibraltar's did). The middle of the whole box is used when it is at sea."""
    if f.get("b"):
        w, s, e, n = f["b"]
        cx, cy = (w + e) / 2, (s + n) / 2
        if not on_land(cx, cy, land):
            f["x"], f["y"] = round(cx, 3), round(cy, 3)
    return f


def build(folder, world_path=None):
    load = lambda name: json.load(open(os.path.join(folder, name + ".geojson"), encoding="utf-8"))["features"]
    land = land_rings(world_path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skill", "map-story", "assets", "world.json"))
    out = []
    for x in load("ne_10m_lakes"):
        p = x["properties"]
        ns = names(p, "name_en", "name", "name_alt")
        if ns and x["geometry"]:
            f = feature(p, x["geometry"], "lake", lake_names(ns))
            outline = [r for r in rings_of(x["geometry"]) if len(r) > 3 and ring_area(r) >= MIN_OUTLINE]
            if outline:   # drawn as water once the camera is close (the 50m map draws only the 37 biggest lakes)
                f["r"] = [[v for pt in rdp_ring(r, 0.008) for v in (round(pt[0] * 100), round(pt[1] * 100))] for r in outline[:3]]
            out.append(f)
    for x in load("ne_10m_geography_marine_polys"):
        p = x["properties"]
        ns = names(p, "name_en", "name", "namealt")
        if ns and x["geometry"]:
            out.append(sea_point(feature(p, x["geometry"], str(p.get("featurecla") or "sea").lower(), ns), land))
    for fname in ("ne_10m_geography_regions_points", "ne_10m_geography_regions_elevation_points"):
        for x in load(fname):
            p = x["properties"]
            ns = names(p, "name_en", "name", "name_alt")
            kind = str(p.get("featurecla") or "").lower()
            if ns and kind != "spot elevation":
                f = feature(p, None, kind, ns, point=(p["long_x"], p["lat_y"]))
                if p.get("elevation") not in (None, "", 0):
                    f["m"] = int(p["elevation"])
                out.append(f)
    for x in load("ne_10m_geography_regions_polys"):
        p = x["properties"]
        ns = names(p, "NAME_EN", "NAME", "NAMEALT")
        if ns and x["geometry"]:
            out.append(feature(p, x["geometry"], str(p.get("FEATURECLA") or "region").lower(), ns))
    canals = {}
    for x in load("ne_10m_rivers_lake_centerlines"):
        p = x["properties"]
        n = p.get("name_en") or p.get("name")
        if n and "canal" in n.lower() and x["geometry"]:
            canals.setdefault(n, []).append(x["geometry"])
    for n, gs in canals.items():
        lines = [r for g in gs for r in rings_of(g)]
        big = max(lines, key=len)
        out.append(feature({}, {"type": "MultiLineString", "coordinates": lines}, "canal", [n], point=big[len(big) // 2]))
    return out


if __name__ == "__main__":
    feats = build(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as fh:
        json.dump({"source": "Natural Earth 10m (public domain), naturalearthdata.com/about/terms-of-use", "f": feats}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"{len(feats)} features -> {sys.argv[2]}")
