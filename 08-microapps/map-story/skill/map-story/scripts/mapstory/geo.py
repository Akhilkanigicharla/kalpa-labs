"""Map data, name lookup and projection for map-story.

Data: assets/world.json, built from Natural Earth (public domain) with the
India point-of-view country file, so India's outline follows the official line;
assets/features.json, named natural features from Natural Earth (tools/build_features.py).
"""
import difflib
import json
import math
import os
import unicodedata

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets")
MAX_LAT = 82.0

# Seas and oceans for italic labels (lon, lat, min zoom span in degrees to show).
SEAS = [
    ("PACIFIC OCEAN", -150, 10, 60), ("PACIFIC OCEAN", 160, 20, 60), ("ATLANTIC OCEAN", -35, 25, 60),
    ("INDIAN OCEAN", 80, -20, 50), ("ARCTIC OCEAN", 0, 84, 80), ("SOUTHERN OCEAN", 20, -62, 80),
    ("ARABIAN SEA", 64, 14, 8), ("BAY OF BENGAL", 88, 14, 8), ("BERING SEA", -178, 58, 10),
    ("MEDITERRANEAN SEA", 18, 35, 10), ("SOUTH CHINA SEA", 114, 13, 10), ("RED SEA", 38, 20, 6),
    ("CARIBBEAN SEA", -75, 15, 10), ("GULF OF MEXICO", -90, 25, 10), ("NORTH SEA", 3, 56, 6),
    ("BLACK SEA", 34, 43.3, 6), ("PERSIAN GULF", 51.5, 27, 5), ("SEA OF JAPAN", 135, 40, 8),
    ("CASPIAN SEA", 50.5, 42, 6), ("LACCADIVE SEA", 75.5, 9, 4), ("ANDAMAN SEA", 96, 11, 5),
]


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalnum())


class World:
    def __init__(self, path=None):
        with open(path or os.path.join(ASSETS, "world.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        q = d["q"]
        self.q = q
        self.countries, self.states, self.places = d["countries"], d["states"], d["places"]
        self.lakes, self.rivers = d["lakes"], d["rivers"]
        self._regions = {}
        for c in self.countries:
            for key in [c["iso"], c["name"], *c["alt"]]:
                self._regions.setdefault(_norm(key), ("country", c))
        for s in self.states:
            for key in [s["name"], *s["alt"], "IND:" + s["name"]]:
                self._regions.setdefault(_norm(key), ("state", s))
        self._places = {}
        ranked = sorted(self.places, key=lambda p: -p["pop"])
        for p in ranked:  # biggest city wins a shared name
            self._places.setdefault(_norm(p["n"]), p)
            self._places.setdefault(_norm(p["n"] + p["c"]), p)
        for p in ranked:  # then other names ("a": Nashik for Nasik, Poona for Pune), never over a town's own name
            for name in p.get("a", []):
                self._places.setdefault(_norm(name), p)
                self._places.setdefault(_norm(name + p["c"]), p)
        # Lakes, seas, straits, canals, mountains, islands (assets/features.json, Natural Earth, public domain): found after
        # towns and regions, so "Victoria" stays the city and "Lake Victoria" is the lake.
        self._features = {}
        fpath = os.path.join(os.path.dirname(path) if path else ASSETS, "features.json")
        if os.path.exists(fpath):
            with open(fpath, encoding="utf-8") as fh:
                drawn = {_norm(lk.get("name") or "") for lk in self.lakes}
                for f in json.load(fh)["f"]:
                    for name in [f["n"], *f.get("a", [])]:
                        self._features.setdefault(_norm(name), f)
                    if f.get("r") and not drawn & {_norm(n) for n in [f["n"], *f.get("a", [])]}:
                        self.lakes.append({"name": f["n"], "rings": f["r"]})   # smaller lakes, same 0.01-degree packing

    # ---------- lookup ----------
    def region(self, name):
        """Country (ISO3 or name) or Indian state. Raises KeyError with suggestions."""
        hit = self._regions.get(_norm(name))
        if hit:
            return hit[1]
        raise KeyError(self._suggest(name, self._regions, "region"))

    def place(self, spec):
        """'Hyderabad', 'Hyderabad, PAK', [lon, lat] or {'lonlat': [lon, lat]} -> (lon, lat)."""
        if isinstance(spec, dict):
            spec = spec.get("lonlat") or spec.get("name")
        if isinstance(spec, (list, tuple)) and len(spec) == 2:
            lon, lat = float(spec[0]), float(spec[1])
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise KeyError(f"lonlat {spec} is out of range: give [longitude, latitude]")
            return lon, lat
        p = self._places.get(_norm(str(spec)))
        if p:
            return p["x"], p["y"]
        hit = self._regions.get(_norm(str(spec)))
        if hit:
            r = hit[1]
            if r.get("lx") is not None:
                return r["lx"], r["ly"]
            b = r["bbox"]
            return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        f = self._features.get(_norm(str(spec)))
        if f:
            return f["x"], f["y"]
        raise KeyError(self._suggest(spec, {**self._places, **self._regions, **self._features}, "place") +
                       " Or give the spot as [longitude, latitude].")

    def view(self, spec):
        """'world', a region name, a place name with zoom, or [w, s, e, n] -> lon/lat box."""
        if spec in (None, "world", "World"):
            return [-170.0, -58.0, 190.0, 78.0]
        if isinstance(spec, (list, tuple)) and len(spec) == 4:
            w, s, e, n = map(float, spec)
            if not (s < n and w < e):
                raise KeyError(f"view {spec} must be [west, south, east, north]")
            return [w, s, e, n]
        if isinstance(spec, dict):
            if "around" in spec:
                lon, lat = self.place(spec["around"])
                span = float(spec.get("span", 6))
                return [lon - span, lat - span * 0.7, lon + span, lat + span * 0.7]
            if "fit" in spec:
                boxes = [self.view(s) for s in spec["fit"]]
                return [min(b[0] for b in boxes), min(b[1] for b in boxes),
                        max(b[2] for b in boxes), max(b[3] for b in boxes)]
        try:
            b = list(self.region(spec)["bbox"])
            if b[2] - b[0] > 300:  # countries crossing the date line (Russia, USA, Fiji)
                b = self._dateline_box(self.region(spec))
            return b
        except KeyError:
            f = self._features.get(_norm(str(spec)))
            if f and f.get("b") and self._places.get(_norm(str(spec))) is None:
                w, s, e, n = f["b"]   # a lake, sea or range: its own box, with some room around it
                pad = max(e - w, n - s) * 0.25 + 0.1
                return [w - pad, s - pad, e + pad, n + pad]
            lon, lat = self.place(spec)
            return [lon - 4, lat - 3, lon + 4, lat + 3]

    def _dateline_box(self, r):
        xs = [v / self.q % 360 for ring in r["rings"] for v in ring[0::2]]
        ys = [v / self.q for ring in r["rings"] for v in ring[1::2]]
        return [min(xs), min(ys), max(xs), max(ys)]

    @staticmethod
    def _suggest(name, table, kind):
        close = difflib.get_close_matches(_norm(str(name)), list(table), n=3, cutoff=0.6)
        hint = f" Close matches: {', '.join(close)}." if close else ""
        return f"Unknown {kind} '{name}'.{hint}"

    def rings(self, region):
        q = self.q
        return [[(r[i] / q, r[i + 1] / q) for i in range(0, len(r), 2)] for r in region["rings"]]


# ---------- projection (Web Mercator in degrees-like units) ----------
def merc(lon, lat):
    lat = max(-MAX_LAT, min(MAX_LAT, lat))
    return lon, math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def merc_box(box):
    x0, y0 = merc(box[0], box[1])
    x1, y1 = merc(box[2], box[3])
    return [x0, y0, x1, y1]


def fit_aspect(mbox, aspect, pad=0.08):
    """Grow a mercator box to the frame aspect (w/h) with padding."""
    x0, y0, x1, y1 = mbox
    w, h = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3)
    w, h = w * (1 + 2 * pad), h * (1 + 2 * pad)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if w / h > aspect:
        h = w / aspect
    else:
        w = h * aspect
    return [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]


def lerp_box(a, b, t):
    """Zoom-aware camera move: centre moves linearly, size moves geometrically."""
    aw, bw = a[2] - a[0], b[2] - b[0]
    w = aw * (bw / aw) ** t
    h = w * (a[3] - a[1]) / aw
    cx = (a[0] + a[2]) / 2 + ((b[0] + b[2]) / 2 - (a[0] + a[2]) / 2) * t
    cy = (a[1] + a[3]) / 2 + ((b[1] + b[3]) / 2 - (a[1] + a[3]) / 2) * t
    return [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
