"""Code checks on a drafted story, before the fact check and the render (2 Jan 2027, after a test Panama Canal video put a
Gatun Lake pin about 30 km off, read 16 words in 3 seconds, said "80 km" twice and stamped a date its line never named).

- A place the brief names that is not in our map stops the order for a person: never guessed (brief_places, Stop).
- Pins and route ends are names from the map, never coordinates the model typed; coordinates only when the brief gives them.
- An English pin label names its own place.
- At most 3 words a second in each subtitle.
- No number said in two scenes.
- A stamped date or number also appears in its own scene's line, so the viewer knows what it marks.
The rules for the writer and the fact checker are here too (RULES, CHECK_RULES), so worker.py stays small.
"""
import math
import re

WORDS_PER_SECOND = 3.0
NEAR_KM = 5.0
RULES = (
    "- Pins and route from/to are place NAMES from the map (towns, regions, lakes, seas, straits, canals, mountains, islands). "
    "Never write [lon, lat] for them unless the brief itself gives those numbers. If a place is not on the map, leave it out.\n"
    "- A town name that fits more than one country (like Dover or Birmingham) must name the country (for example \"Dover, UK\").\n"
    "- A pin's label names the place it sits on.\n"
    "- At most 3 words per second of the scene's duration in each subtitle.\n"
    "- Say each number and each fact once in the whole video.\n"
    "- A stamp's date or number also appears in the same scene's subtitle, with what it marks (\"opened on 15 August 1914\").\n"
    "- A canal, strait, road or route that ships or people use in both directions is never told as one direction "
    "(say \"links the Atlantic and the Pacific\", not \"ships enter at Colón\"), unless the brief says so.\n")
CHECK_RULES = (" Also a problem: a line telling a two-way canal, strait or route as one direction (\"ships enter at X\") "
               "when the brief does not say so, and a fact or number said twice.")


class Stop(Exception):
    """The order needs a person now; another try would only guess."""


def _km(a, b):
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, (b[1] - a[1]) * 110.57)


def _nums(text):
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text or "")) if len(n.replace(",", "")) >= 2}


def brief_text(brief):
    return " ".join(str(brief.get(k) or "") for k in ("topic", "facts", "places"))


def split_places(text):
    out = []
    for part in re.split(r"[;\n]+", str(text or "")):
        for p in [x.strip(" .") for x in re.split(r",|\band\b|\s&\s", part)]:
            if not p:
                continue
            if re.fullmatch(r"[A-Z]{2,3}", p) and out:   # "Hyderabad, IND" or "London, UK"
                out[-1] += ", " + p
            else:
                out.append(p)
    return out


def brief_places(brief, world):
    """Every place the customer listed must be on our map by name; otherwise a person finishes the order."""
    missing = []
    for p in split_places(brief.get("places")):
        if re.search(r"-?\d+(\.\d+)?\s*,?\s*-?\d+(\.\d+)?", p):
            continue   # coordinates the customer gave
        try:
            world.place(p)
        except KeyError:
            try:
                world.view(p)
            except (KeyError, ValueError):
                missing.append(p)
    if missing:
        raise Stop("not on our map: " + ", ".join(missing[:5]) + " (a person adds or checks them; never guessed)")


def _coord_ok(spec, brief):
    if not isinstance(spec, (list, tuple)):
        return True
    text = brief_text(brief)
    return all(re.search(r"(?<![\d.])" + re.escape(f"{float(v):g}"), text) or str(v) in text for v in spec)


def _label_ok(place, label, world):
    if label in (None, "") or not isinstance(place, str):
        return True
    words = [w for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", place.split(",")[0].lower()) if w not in ("lake", "city", "mount", "strait")]
    if any(w in str(label).lower() for w in words):
        return True
    try:
        at = world.place(place)
    except KeyError:
        return True   # the map check names it
    for piece in str(label).split(","):
        try:
            if _km(at, world.place(piece.strip())) <= NEAR_KM:
                return True
        except KeyError:
            continue
    return False


def scene_texts(sc):
    out = []
    for key in ("subtitle", "card", "stamp", "number"):
        v = sc.get(key)
        if isinstance(v, dict):
            out += [str(v[k]) for k in ("text", "label", "value") if v.get(k) not in (None, "")]
        elif v not in (None, ""):
            out.append(str(v))
    out += [str(x.get("label")) for x in (sc.get("pins") or []) + (sc.get("routes") or []) if isinstance(x, dict) and x.get("label")]
    return out


def check(story, brief, world):
    """Problems as plain lines for the writer (empty list = fine)."""
    errs, seen = [], {}
    english = (brief.get("lang") or "en") == "en"
    for i, sc in enumerate(story.get("scenes") or [], 1):
        if not isinstance(sc, dict):
            continue
        for pin in sc.get("pins") or []:
            if not isinstance(pin, dict):
                continue
            place = pin.get("place")
            if not _coord_ok(place, brief):
                errs.append(f"Scene {i}: pin {place} is typed coordinates; use the place's name from the map, or leave it out.")
            elif isinstance(place, str) and getattr(world, "town_ambiguous", None):
                amb = world.town_ambiguous(place, sc.get("view"))
                if amb:
                    c_list = ", ".join(sorted(amb))
                    errs.append(f'Scene {i}: pin "{place}" fits towns in more than one country ({c_list}); name the one the brief means, as "{place}, CODE".')
            if english and not _label_ok(place, pin.get("label"), world):
                errs.append(f"Scene {i}: pin label \"{pin.get('label')}\" does not name its place \"{place}\".")
        for r in sc.get("routes") or []:
            if isinstance(r, dict):
                if not (_coord_ok(r.get("from"), brief) and _coord_ok(r.get("to"), brief)):
                    errs.append(f"Scene {i}: a route starts or ends at typed coordinates; use place names from the map (via points may stay).")
                for end in ("from", "to"):
                    pt = r.get(end)
                    if isinstance(pt, str) and getattr(world, "town_ambiguous", None):
                        amb = world.town_ambiguous(pt, sc.get("view"))
                        if amb:
                            c_list = ", ".join(sorted(amb))
                            errs.append(f'Scene {i}: route {end} "{pt}" fits towns in more than one country ({c_list}); name the country.')
        dur = float(sc.get("duration") or 0) or 1.0
        words = len(str(sc.get("subtitle") or "").split())
        if words > WORDS_PER_SECOND * dur + 0.5:
            errs.append(f"Scene {i}: {words} words in {dur:g} s; at most {int(WORDS_PER_SECOND * dur)} (3 a second). Shorten it or make the scene longer.")
        line = " ".join(str(sc.get(k) or "") if not isinstance(sc.get(k), dict) else str(sc[k].get("text", "")) for k in ("subtitle", "card"))
        stamp = sc.get("stamp")
        stamp = stamp.get("text") if isinstance(stamp, dict) else stamp
        if stamp and not _nums(stamp) <= _nums(line):
            errs.append(f"Scene {i}: the stamp \"{stamp}\" is not in the scene's line; say in the subtitle what that date or number is.")
        for n in set().union(*[_nums(t) for t in scene_texts(sc)] or [set()]):
            if n in seen and seen[n] != i:
                errs.append(f"{n} is said in scene {seen[n]} and scene {i}; say each number once.")
            seen.setdefault(n, i)
    return errs
