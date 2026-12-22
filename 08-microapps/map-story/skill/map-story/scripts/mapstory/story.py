"""Story file (JSON) loading and checking. See references/story-format.md."""
import json

from .text import needs_indic, shaping_ok

ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
SCENE_KEYS = {"duration", "view", "highlight", "pins", "routes", "card", "number", "stamp", "subtitle", "note"}
COLORS = {"accent", "accent2", "accent3", "ink"}
MODES = ("plane", "train", "car", "bus", "boat")
UNITS = {"km": 1.0, "mi": 0.621371}


class StoryError(ValueError):
    pass


def load(path):
    with open(path, encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError as e:
            raise StoryError(f"{path} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}")


def _as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def normalise(story, world):
    """Fill defaults, resolve every name, and return (story, warnings). Raises StoryError listing all problems."""
    errs, warns = [], []
    s = dict(story)
    s.setdefault("aspect", "9:16")
    if s["aspect"] not in ASPECTS:
        errs.append(f"aspect '{s['aspect']}' must be one of {', '.join(ASPECTS)}")
    s.setdefault("fps", 24)
    if not isinstance(s["fps"], int) or not 10 <= s["fps"] <= 60:
        errs.append("fps must be a whole number from 10 to 60")
    s.setdefault("style", "atlas")
    if s["style"] not in ("atlas", "night"):
        errs.append("style must be 'atlas' or 'night'")
    scenes = s.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise StoryError("story needs a non-empty 'scenes' list")
    if len(scenes) > 40:
        errs.append("keep a story to 40 scenes or fewer (split long videos into parts)")
    out = []
    total = 0.0
    for i, sc in enumerate(scenes, 1):
        where = f"scene {i}"
        if not isinstance(sc, dict):
            errs.append(f"{where} must be an object")
            continue
        extra = set(sc) - SCENE_KEYS
        if extra:
            errs.append(f"{where}: unknown keys {sorted(extra)} (allowed: {sorted(SCENE_KEYS)})")
        sc = dict(sc)
        d = sc.get("duration", 4)
        if not isinstance(d, (int, float)) or not 0.8 <= d <= 20:
            errs.append(f"{where}: duration must be 0.8 to 20 seconds")
            d = 4
        sc["duration"] = float(d)
        total += sc["duration"]
        v = sc.get("view", "world")
        if not (isinstance(v, dict) and ("from" in v or "to" in v)):
            v = {"from": v, "to": v, "push": True}
        try:
            sc["_from"] = world.view(v.get("from", v.get("to")))
            sc["_to"] = world.view(v.get("to", v.get("from")))
        except KeyError as e:
            errs.append(f"{where}: {e.args[0]}")
            sc["_from"] = sc["_to"] = world.view("world")
        sc["_push"] = bool(v.get("push"))
        hl = []
        for h in _as_list(sc.get("highlight")):
            h = {"region": h} if isinstance(h, str) else dict(h)
            try:
                h["_region"] = world.region(h["region"])
            except (KeyError, TypeError) as e:
                errs.append(f"{where} highlight: {e.args[0] if e.args else e}")
                continue
            h.setdefault("at", 0.3)
            h.setdefault("color", "accent")
            hl.append(h)
        sc["_highlight"] = hl
        pins = []
        for p in _as_list(sc.get("pins")):
            p = {"place": p} if isinstance(p, (str, list)) else dict(p)
            try:
                p["_xy"] = world.place(p.get("place") or p.get("lonlat"))
            except KeyError as e:
                errs.append(f"{where} pin: {e.args[0]}")
                continue
            p.setdefault("label", p["place"] if isinstance(p.get("place"), str) else "")
            p.setdefault("at", 0.4)
            p.setdefault("color", "accent")
            pins.append(p)
        sc["_pins"] = pins
        routes = []
        for r in _as_list(sc.get("routes")):
            r = dict(r)
            stops = [r.get("from")] + list(r.get("via", [])) + [r.get("to")]
            try:
                r["_pts"] = [world.place(x) for x in stops]
            except (KeyError, TypeError) as e:
                errs.append(f"{where} route: {e.args[0] if e.args else 'needs from and to'}")
                continue
            r.setdefault("at", 0.3)
            r.setdefault("dur", max(0.8, sc["duration"] - r["at"] - 0.6))
            r.setdefault("color", "accent")
            if r.get("mode") is not None and r["mode"] not in MODES:
                errs.append(f"{where} route: mode must be one of {', '.join(MODES)}")
            dist = r.get("distance")
            if dist is not None:
                dist = {"unit": dist} if isinstance(dist, str) else dist
                dtotal = dist.get("total") if isinstance(dist, dict) else None
                if not isinstance(dist, dict) or dist.get("unit", "km") not in UNITS or (
                        dtotal is not None and (isinstance(dtotal, bool) or not isinstance(dtotal, (int, float))
                                               or not 0 < dtotal <= 50000)):
                    errs.append(f"{where} route: distance must be \"km\", \"mi\" or "
                                "{\"unit\": \"km\", \"total\": 1450} (total = the real trip length, up to 50,000)")
                else:
                    r["_distance"] = {"unit": dist.get("unit", "km"), "total": dtotal}
            routes.append(r)
        sc["_routes"] = routes
        for key in ("card", "number", "stamp"):
            val = sc.get(key)
            if isinstance(val, (str, int, float)):
                val = {"text" if key != "number" else "value": str(val)}
            if val is not None:
                val = dict(val)
                val.setdefault("at", 0.2 if key == "card" else 0.5)
                if key == "number" and not str(val.get("value", "")).strip():
                    errs.append(f"{where}: number needs a value")
                if key in ("card", "stamp") and not str(val.get("text", "")).strip():
                    errs.append(f"{where}: {key} needs text")
            sc["_" + key] = val
        for key, limit in (("subtitle", 220),):
            if len(sc.get(key) or "") > limit:
                errs.append(f"{where}: {key} is over {limit} characters; split it across scenes")
        texts = [sc.get("subtitle") or ""] + [(sc.get("_card") or {}).get("text", "")] + [p["label"] for p in pins]
        if any(needs_indic(t) for t in texts) and not shaping_ok():
            warns.append(f"{where}: Telugu/Hindi text may show broken letters here (Pillow has no libraqm)")
        for t in ("_highlight", "_pins", "_routes"):
            for item in sc[t]:
                if item.get("color") not in COLORS and not str(item.get("color", "")).startswith("#"):
                    errs.append(f"{where}: colour '{item.get('color')}' must be one of {sorted(COLORS)} or #rrggbb")
        out.append(sc)
    if total > 180:
        warns.append(f"total length {total:.0f} s is long for a reel; 30-60 s works best")
    if errs:
        raise StoryError("Story problems:\n- " + "\n- ".join(errs))
    s["scenes"] = out
    s["_total"] = total
    return s, warns
