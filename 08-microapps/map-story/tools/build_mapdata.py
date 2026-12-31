"""Build the compact map data bundled in the map-story skill.

Source: Natural Earth (public domain, naturalearthdata.com), India point-of-view
country file so India's boundary follows the official Survey of India line.
Usage: python3 -I build_mapdata.py <folder with the Natural Earth geojson files> <out world.json>
"""
import json
import sys

FINE = {"IND", "LKA", "BGD", "NPL", "BTN"}  # kept at ~1 km detail for close-ups
Q = 100  # store degrees * 100 as ints (0.01 deg, about 1.1 km)


def rdp(pts, eps):
    """Iterative Douglas-Peucker on a list of (x, y)."""
    if len(pts) < 4:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        norm = (dx * dx + dy * dy) ** 0.5 or 1e-12
        best, idx = -1.0, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            d = abs(dy * px - dx * py + bx * ay - by * ax) / norm
            if d > best:
                best, idx = d, i
        if best > eps and idx > 0:
            keep[idx] = True
            stack.append((a, idx))
            stack.append((idx, b))
    return [p for p, k in zip(pts, keep) if k]


def area(ring):
    s = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def rings_of(geom):
    if geom is None:
        return []
    if geom["type"] == "Polygon":
        polys = [geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        polys = geom["coordinates"]
    else:
        return []
    return [poly[0] for poly in polys]  # outer rings only; holes are rare at this scale


def inside(x, y, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def edge_dist(x, y, ring):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1e-12)))
        best = min(best, (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2)
    return best ** 0.5


def label_point(ring):
    """Point well inside the polygon (coarse pole of inaccessibility), for state names."""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    best = (-1, (x0 + x1) / 2, (y0 + y1) / 2)
    for span in (1.0, 0.25):
        cx, cy = best[1], best[2]
        w, h = (x1 - x0) * span, (y1 - y0) * span
        for i in range(21):
            for j in range(21):
                x = cx - w / 2 + w * i / 20 if span < 1 else x0 + (x1 - x0) * i / 20
                y = cy - h / 2 + h * j / 20 if span < 1 else y0 + (y1 - y0) * j / 20
                if inside(x, y, ring):
                    d = edge_dist(x, y, ring)
                    if d > best[0]:
                        best = (d, x, y)
    return round(best[1], 3), round(best[2], 3)


def pack(ring):
    flat = []
    for x, y in ring:
        flat += [round(x * Q), round(y * Q)]
    return flat


def simplify_rings(geom, eps, min_area):
    rings = [[(p[0], p[1]) for p in r] for r in rings_of(geom)]
    rings.sort(key=area, reverse=True)
    out = []
    for i, r in enumerate(rings):
        if i > 0 and area(r) < min_area:
            continue
        s = rdp(r[:-1] if r[0] == r[-1] else r, eps)
        if len(s) >= 3:
            out.append(pack(s))
    return out


def bbox(rings):
    xs = [v for r in rings for v in r[0::2]]
    ys = [v for r in rings for v in r[1::2]]
    return [min(xs) / Q, min(ys) / Q, max(xs) / Q, max(ys) / Q]


def lines_of(geom):
    if geom["type"] == "LineString":
        return [geom["coordinates"]]
    if geom["type"] == "MultiLineString":
        return geom["coordinates"]
    return []


def main(src, out):
    data = {"source": "Natural Earth (public domain), India POV boundaries", "q": Q,
            "countries": [], "states": [], "places": [], "lakes": [], "rivers": []}
    countries = json.load(open(f"{src}/ne_10m_admin_0_countries_ind.geojson", encoding="utf-8"))
    for f in countries["features"]:
        p = f["properties"]
        fine = (p.get("ADM0_A3_IN") or p.get("ADM0_A3")) in FINE
        rings = simplify_rings(f["geometry"], 0.008 if fine else 0.03, 0.005 if fine else 0.05)
        if not rings:
            continue
        names = {p.get("ADMIN"), p.get("NAME"), p.get("NAME_LONG"), p.get("FORMAL_EN"), p.get("NAME_EN")}
        data["countries"].append({
            "iso": p.get("ADM0_A3_IN") or p.get("ADM0_A3"), "name": p.get("NAME_EN") or p.get("ADMIN"),
            "label": p.get("NAME") or p.get("NAME_EN"),
            "alt": sorted(n for n in names if n), "lx": p.get("LABEL_X"), "ly": p.get("LABEL_Y"),
            "bbox": bbox(rings), "lbox": bbox(rings[:1]), "rings": rings})
    states = json.load(open(f"{src}/ne_10m_admin_1_states_provinces.geojson", encoding="utf-8"))
    for f in states["features"]:
        p = f["properties"]
        if p.get("adm0_a3") != "IND":
            continue
        rings = simplify_rings(f["geometry"], 0.006, 0.003)
        if rings:
            big = [(rings[0][i] / Q, rings[0][i + 1] / Q) for i in range(0, len(rings[0]), 2)]
            lx, ly = label_point(big)
            data["states"].append({"iso": "IND", "name": p.get("name_en") or p.get("name"),
                                   "alt": sorted({n for n in (p.get("name"), p.get("name_alt"), p.get("woe_name")) if n}),
                                   "lx": lx, "ly": ly,
                                   "bbox": bbox(rings), "lbox": bbox(rings[:1]), "rings": rings})
    # 10m places (7,300+, 214 in India) so customers' towns resolve; other names (Nashik, Poona, Benares...) as "a".
    places = json.load(open(f"{src}/ne_10m_populated_places_simple.geojson", encoding="utf-8"))
    for f in places["features"]:
        p = f["properties"]
        alt = sorted({a.strip() for a in str(p.get("namealt") or "").split("|") if a.strip() and a.strip() != p["name"]})
        row = {"n": p["name"], "c": p.get("adm0_a3"), "x": round(p["longitude"], 3),
               "y": round(p["latitude"], 3), "pop": int(p.get("pop_max") or 0), "cap": bool(p.get("adm0cap"))}
        if alt:
            row["a"] = alt
        data["places"].append(row)
    lakes = json.load(open(f"{src}/ne_50m_lakes.geojson", encoding="utf-8"))
    for f in lakes["features"]:
        rings = simplify_rings(f["geometry"], 0.03, 0.3)
        if rings and area([(r[i] / Q, r[i + 1] / Q) for r in rings[:1] for i in range(0, len(r), 2)]) > 0.3:
            data["lakes"].append({"name": f["properties"].get("name"), "rings": rings})
    rivers = json.load(open(f"{src}/ne_50m_rivers_lake_centerlines.geojson", encoding="utf-8"))
    for f in rivers["features"]:
        for line in lines_of(f["geometry"]):
            s = rdp([(c[0], c[1]) for c in line], 0.03)
            if len(s) >= 2:
                data["rivers"].append({"name": f["properties"].get("name"), "line": pack(s)})
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print(len(data["countries"]), "countries,", len(data["states"]), "Indian states,", len(data["places"]),
          "places,", len(data["lakes"]), "lakes,", len(data["rivers"]), "river lines")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
