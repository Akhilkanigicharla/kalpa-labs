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


ISO2_TO_ISO3 = {
    "UK": "GBR", "GB": "GBR", "US": "USA", "IN": "IND", "PK": "PAK", "FR": "FRA", "DE": "DEU", "IT": "ITA", "ES": "ESP",
    "CN": "CHN", "JP": "JPN", "RU": "RUS", "AU": "AUS", "CA": "CAN", "NZ": "NZL", "ZA": "ZAF", "BR": "BRA", "MX": "MEX",
    "ID": "IDN", "EG": "EGY", "SA": "SAU", "AE": "ARE", "BD": "BGD", "LK": "LKA", "NP": "NPL", "SG": "SGP", "MY": "MYS",
    "TH": "THA", "VN": "VNM", "KR": "KOR", "TR": "TUR", "GR": "GRC", "NL": "NLD", "BE": "BEL", "CH": "CHE",
}

TELUGU_NAMES = {
    "హైదరాబాద్": "Hyderabad", "విజయవాడ": "Vijayawada", "విశాఖపట్నం": "Vishakhapatnam",
    "వైజాగ్": "Vishakhapatnam", "తిరుపతి": "Tirupati", "వరంగల్": "Warangal",
    "గుంటూరు": "Guntur", "నెల్లూరు": "Nellore", "కర్నూలు": "Kurnool",
    "రాజమండ్రి": "Rajahmundry", "రాజమహేంద్రవరం": "Rajahmundry", "కడప": "Kadapa",
    "అనంతపురం": "Anantapur", "నిజామాబాద్": "Nizamabad", "ఖమ్మం": "Khammam", "నల్గొండ": "Nalgonda",
    "భారతదేశం": "India", "భారత్": "India", "ఇండియా": "India", "తెలంగాణ": "Telangana",
    "ఆంధ్రప్రదేశ్": "Andhra Pradesh", "ఆంధ్ర ప్రదేశ్": "Andhra Pradesh",
    "బెంగళూరు": "Bengaluru", "చెన్నై": "Chennai", "ముంబై": "Mumbai",
    "ఢిల్లీ": "Delhi", "కోల్‌కతా": "Kolkata", "అమరావతి": "Amaravati",
}

EXTRA_FEATURES = [
    {"n": "Bering Strait", "k": "strait", "x": -168.966, "y": 65.975, "a": ["Strait of Bering"], "b": [-171.0, 65.5, -167.0, 66.5]},
    {"n": "Strait of Hormuz", "k": "strait", "x": 56.40, "y": 26.56, "a": ["Hormuz Strait"], "b": [55.8, 25.8, 57.0, 27.2]},
    {"n": "Tarifa", "k": "city", "x": -5.604, "y": 36.013, "c": "ESP", "a": ["Tarifa, Spain", "Tarifa, ESP"]},
    {"n": "Paris, USA", "k": "city", "x": -95.555, "y": 33.660, "a": ["Paris, US", "Paris, TX", "Paris TX", "Paris USA"]},
    {"n": "Cambridge, USA", "k": "city", "x": -71.106, "y": 42.375, "a": ["Cambridge, US", "Cambridge, MA", "Cambridge MA", "Cambridge USA"]},
    *[{"n": f"Springfield, {st}", "k": "city", "x": x, "y": y, "c": "USA", "a": [f"Springfield {st}", f"Springfield, {full}"]}
      for st, full, x, y in [("IL", "Illinois", -89.65, 39.82), ("MO", "Missouri", -93.32, 37.18),
                             ("MA", "Massachusetts", -72.58, 42.12), ("OH", "Ohio", -83.8, 39.92), ("OR", "Oregon", -122.978, 44.052)]],
]


def _norm(s):
    raw = str(s or "").strip()
    if any("\u0c00" <= ch <= "\u0c7f" for ch in raw):
        raw = TELUGU_NAMES.get(raw) or TELUGU_NAMES.get(raw.strip(" .,")) or raw
    s = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode().lower()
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
        self._town_countries = {}
        ranked = sorted(self.places, key=lambda p: -p["pop"])
        for p in ranked:  # biggest city wins a shared name
            self._places.setdefault(_norm(p["n"]), p)
            self._places.setdefault(_norm(p["n"] + p["c"]), p)
            for name in [p["n"], *p.get("a", [])]:
                self._town_countries.setdefault(_norm(name), {}).setdefault(p["c"], p["pop"])  # biggest there
        for p in ranked:  # then other names ("a": Nashik for Nasik, Poona for Pune), never over a town's own name
            names = list(p.get("a", []))
            if p["n"] == "Vishakhapatnam":
                names.extend(["Visakhapatnam", "Vizag"])
            for name in names:
                self._places.setdefault(_norm(name), p)
                self._places.setdefault(_norm(name + p["c"]), p)
        # Lakes, seas, straits, canals, mountains, islands (assets/features.json, Natural Earth, public domain): found after
        # towns and regions, so "Victoria" stays the city and "Lake Victoria" is the lake.
        self._features = {}
        fpath = os.path.join(os.path.dirname(path) if path else ASSETS, "features.json")
        drawn = {_norm(lk.get("name") or "") for lk in self.lakes}
        raw_features = []
        if os.path.exists(fpath):
            with open(fpath, encoding="utf-8") as fh:
                raw_features = json.load(fh)["f"]
                for f in raw_features:
                    for name in [f["n"], *f.get("a", [])]:
                        self._features.setdefault(_norm(name), f)
                    if f.get("r") and not drawn & {_norm(n) for n in [f["n"], *f.get("a", [])]}:
                        self.lakes.append({"name": f["n"], "rings": f["r"]})   # smaller lakes, same 0.01-degree packing

        for f in EXTRA_FEATURES:
            for name in [f["n"], *f.get("a", [])]:
                self._features.setdefault(_norm(name), f)

        # Pre-existing names set: a short name made by code may never replace a name the map already has
        existing_keys = set(self._places.keys()) | set(self._regions.keys()) | set(self._features.keys())

        # Safe feature aliases (bare names of straits are never added; existing keys are never overwritten)
        for f in raw_features + EXTRA_FEATURES:
            fnames = [f["n"], *f.get("a", [])]
            for n in fnames:
                nl = n.lower()
                for prefix in ("mount ", "mt. ", "mt "):
                    if nl.startswith(prefix):
                        short = n[len(prefix):].strip()
                        for alias in [short, "Mount " + short, "Mt " + short, "Mt. " + short]:
                            k = _norm(alias)
                            if k and k not in existing_keys:
                                self._features.setdefault(k, f)
                        break

                # Straits: NO bare strait names!
                if nl.startswith("strait of "):
                    b = n[10:].strip()
                    for alias in [f"{b} Strait", f"{b} Straits"]:
                        k = _norm(alias)
                        if k and k not in existing_keys:
                            self._features.setdefault(k, f)
                elif nl.endswith(" strait") or nl.endswith(" straits"):
                    b = n[:-8].strip() if nl.endswith(" straits") else n[:-7].strip()
                    alias = f"Strait of {b}"
                    k = _norm(alias)
                    if k and k not in existing_keys:
                        self._features.setdefault(k, f)

                if "bosporus" in nl or "bosphorus" in nl:
                    alt = n.replace("Bosporus", "Bosphorus").replace("bosporus", "bosphorus") if "bosporus" in nl else n.replace("Bosphorus", "Bosporus").replace("bosphorus", "bosporus")
                    k = _norm(alt)
                    if k and k not in existing_keys:
                        self._features.setdefault(k, f)

    # ---------- lookup ----------
    def town_countries(self, name):
        """Set of ISO3 country codes for towns sharing this name, or empty set."""
        return set(self._town_countries.get(_norm(name), ()))

    def town_ambiguous(self, place, view=None):
        """A bare town name that fits several countries: their ISO3 codes, or None when the view or a far bigger town settles it."""
        if not isinstance(place, str) or "," in place:
            return None
        cs, p = self._town_countries.get(_norm(place), {}), self._places.get(_norm(place))
        if len(cs) <= 1:
            return None
        try:
            v_iso = self.region(view).get("iso") if isinstance(view, str) else None
        except KeyError:
            v_iso = None
        if p and (v_iso == p["c"] or v_iso not in cs and p["pop"] >= 10 * max(n for c, n in cs.items() if c != p["c"])):
            return None   # London alone is the UK's, except in a story that looks at Canada
        return set(cs)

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
        s_str = str(spec or "")
        p = self._places.get(_norm(s_str))
        if p:
            return p["x"], p["y"]
        if "," in s_str:
            city, _, cpart = s_str.partition(",")
            city = city.strip()
            cpart = cpart.strip()
            iso = ISO2_TO_ISO3.get(cpart.upper()) or cpart.upper()
            if len(iso) != 3:
                try:
                    iso = self.region(cpart).get("iso") or iso
                except KeyError:
                    pass
            p = self._places.get(_norm(city + iso))
            if p:
                return p["x"], p["y"]
        hit = self._regions.get(_norm(s_str))
        if hit:
            r = hit[1]
            if r.get("lx") is not None:
                return r["lx"], r["ly"]
            b = r["bbox"]
            return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        f = self._features.get(_norm(s_str))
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
