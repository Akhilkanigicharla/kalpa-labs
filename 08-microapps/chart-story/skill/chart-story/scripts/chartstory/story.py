"""Load and check a Chart Story file. `normalise` lists every problem at once, in plain words."""
import csv
import json
import os
import re

from .text import needs_indic, shaping_ok

ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
STYLES = ("paper", "night")
TYPES = ("race", "line", "compare", "card")
UNIT_STYLES = ("indian", "western", "plain", "short", "short-indian")
MAX_SCENES, MAX_TOTAL, MAX_SERIES, MAX_PERIODS = 30, 180.0, 40, 400
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
SCENE_KEYS = {"type", "duration", "title", "small", "subtitle", "periods", "series", "csv", "top", "highlight", "colors",
              "unit", "items", "text", "zero", "note", "hold", "cumulative", "fixed_scale", "summary", "marker"}
MARKERS = {"mean": "Average", "median": "Median"}


class StoryError(Exception):
    pass


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            story = json.load(fh)
    except json.JSONDecodeError as e:
        raise StoryError(f"Story problems:\n- {path} is not valid JSON (line {e.lineno}, column {e.colno}: {e.msg})")
    story["_dir"] = os.path.dirname(os.path.abspath(path))
    return story


def digits(s):
    """Commas and dots as people type them: 1,234.5 and 1,23,456, or 1.234,5 and 2,5 (a comma for the decimals). Else ''."""
    if re.fullmatch(r"\d{1,3}(,\d{2,3})*,\d{3}(\.\d*)?", s) and not s.startswith("0,"):
        return s.replace(",", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+,\d+|\d{1,3}(\.\d{3}){2,}", s):
        return s.replace(".", "").replace(",", ".")
    if re.fullmatch(r"\d+,\d+", s):
        return s.replace(",", ".")
    return s if re.fullmatch(r"(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", s) else ""


def num(x):
    """The number in a cell, None for an empty cell, "bad" when it is not a number."""
    if x is None or x == "":
        return None
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    m = re.fullmatch(r"([+-]?)\s*(?:Rs\.?|INR|USD|EUR|GBP|[₹$€£])?\s*([+-]?)([\d.,]+(?:[eE][+-]?\d+)?)\s*%?", str(x).strip(), re.IGNORECASE)
    got = digits(m[3]) if m and not (m[1] and m[2]) else ""
    return (-float(got) if "-" in (m[1], m[2]) else float(got)) if got else "bad"


def read_csv(path):
    """Wide CSV: first column = period, other columns = one series each (header = series name)."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.reader(fh) if any(c.strip() for c in r)]
    if len(rows) < 2 or len(rows[0]) < 2:
        raise ValueError("needs a header row and at least one data row, with the period in the first column")
    names = [h.strip() for h in rows[0][1:]]
    periods = [r[0].strip() for r in rows[1:]]
    series = {n: [num(r[i + 1]) if i + 1 < len(r) else None for r in rows[1:]] for i, n in enumerate(names)}
    return periods, series


def normalise(story, *_):
    errs, warns = [], []
    s = {k: v for k, v in story.items()}
    s.setdefault("aspect", "9:16")
    s.setdefault("style", "paper")
    s.setdefault("fps", 24)
    s.setdefault("unit", {})
    if s["aspect"] not in ASPECTS:
        errs.append(f"aspect '{s['aspect']}' is not one of {', '.join(ASPECTS)}")
    if s["style"] not in STYLES:
        errs.append(f"style '{s['style']}' is not one of {', '.join(STYLES)}")
    if s["fps"] not in (24, 25, 30):
        errs.append("fps must be 24, 25 or 30")
    unit_err(s["unit"], "story unit", errs)
    scenes = s.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errs.append("'scenes' must be a list with at least one scene")
        scenes = []
    if len(scenes) > MAX_SCENES:
        errs.append(f"{len(scenes)} scenes: keep it to {MAX_SCENES} or fewer")
    out, t = [], 0.0
    names = []  # every series name in order of first use: gives each one a steady colour
    for i, sc in enumerate(scenes[:MAX_SCENES], 1):
        where = f"scene {i}"
        if not isinstance(sc, dict):
            errs.append(f"{where} must be an object")
            continue
        sc = dict(sc)
        for k in sc:
            if k not in SCENE_KEYS and not k.startswith("_"):
                errs.append(f"{where}: unknown key '{k}' (allowed: {', '.join(sorted(SCENE_KEYS))})")
        typ = sc.get("type")
        if typ not in TYPES:
            errs.append(f"{where}: type must be one of {', '.join(TYPES)}")
            continue
        d = sc.get("duration")
        if not isinstance(d, (int, float)) or not 1 <= d <= 60:
            errs.append(f"{where}: duration must be 1-60 seconds")
            d = 5
        sc["duration"] = float(d)
        sc["unit"] = {**s["unit"], **(sc.get("unit") or {})}
        unit_err(sc["unit"], f"{where} unit", errs)
        for key, lim in (("title", 90), ("small", 120), ("subtitle", 220), ("text", 120), ("note", 2000)):
            v = sc.get(key)
            if v is not None and (not isinstance(v, str) or len(v) > lim):
                errs.append(f"{where}: '{key}' must be text up to {lim} characters")
        if typ in ("race", "line"):
            data_err(s, sc, where, errs, warns)
            names += [n for n in sc.get("series", {}) if n not in names]
            cum = sc.get("cumulative", False)
            if not isinstance(cum, bool):
                errs.append(f"{where}: cumulative must be true or false")
            elif cum and isinstance(sc.get("series"), dict):
                sc["series"] = {n: running_sum(v) if isinstance(v, list) and all(isinstance(x, float) for x in v) else v
                                for n, v in sc["series"].items()}
            if typ == "race":
                top = sc.get("top", 8)
                if not isinstance(top, int) or not 3 <= top <= 15:
                    errs.append(f"{where}: top must be a whole number from 3 to 15")
                sc["top"] = top if isinstance(top, int) else 8
                race_extras(sc, where, errs)
        elif typ == "compare":
            items = sc.get("items")
            if not isinstance(items, list) or not 2 <= len(items) <= 5:
                errs.append(f"{where}: compare needs 'items', a list of 2-5 {{\"label\", \"value\"}}")
                items = []
            clean = []
            for j, it in enumerate(items, 1):
                v = num(it.get("value")) if isinstance(it, dict) else "bad"
                if not isinstance(it, dict) or not isinstance(it.get("label"), str) or v in (None, "bad"):
                    errs.append(f"{where} item {j}: needs a text 'label' and a number 'value'")
                    continue
                clean.append({**it, "value": v})
                names += [it["label"]] if it["label"] not in names else []
            sc["items"] = clean
        elif typ == "card" and not isinstance(sc.get("text"), str):
            errs.append(f"{where}: a card needs 'text'")
        if typ != "race":
            for k in ("fixed_scale", "summary", "marker"):
                if k in sc:
                    errs.append(f"{where}: '{k}' only works in a race scene")
        if typ not in ("race", "line") and "cumulative" in sc:
            errs.append(f"{where}: 'cumulative' only works in a race or line scene")
        for name, c in (sc.get("colors") or {}).items():
            if not (isinstance(c, str) and (HEX.match(c) or c in ("accent", "accent2", "accent3", "muted"))):
                errs.append(f"{where}: colour for '{name}' must be #rrggbb or accent/accent2/accent3/muted")
        hl = sc.get("highlight", [])
        if not isinstance(hl, list) or not all(isinstance(h, str) for h in hl):
            errs.append(f"{where}: highlight must be a list of series names")
        elif typ in ("race", "line"):
            for h in hl:
                if h not in sc.get("series", {}):
                    errs.append(f"{where}: highlight '{h}' is not one of the series")
        texts = " ".join(str(sc.get(k) or "") for k in ("title", "small", "subtitle", "text"))
        if needs_indic(texts) and not shaping_ok():
            warns.append(f"{where}: Telugu/Hindi text, but this Pillow has no text shaping (libraqm): letters may not join")
        sc["_from"], sc["_to"] = t, t + sc["duration"]
        t += sc["duration"]
        out.append(sc)
    if t > MAX_TOTAL:
        errs.append(f"the video is {t:.1f} s long; keep it to {MAX_TOTAL:.0f} s or less")
    if errs:
        raise StoryError("Story problems:\n- " + "\n- ".join(errs))
    s["scenes"], s["_total"], s["_names"] = out, t, names
    return s, warns


def race_extras(sc, where, errs):
    """Ideas from the best-starred open-source chart races (dexplo/bar_chart_race, hatemhosny/racing-bars; MIT, no code copied): fixed scale, a running total, an
    average or median line."""
    if not isinstance(sc.get("fixed_scale", False), bool):
        errs.append(f"{where}: fixed_scale must be true or false")
    summ = sc.get("summary")
    if summ is not None and (not isinstance(summ, str) or not 1 <= len(summ) <= 40):
        errs.append(f"{where}: summary must be a short label (up to 40 characters) shown before the running total")
    m = sc.get("marker")
    if m is None:
        return
    if isinstance(m, str):
        m = {"kind": m}
    if not isinstance(m, dict) or m.get("kind") not in MARKERS:
        errs.append(f"{where}: marker must be \"mean\" or \"median\" (or {{\"kind\": \"mean\", \"label\": \"...\"}})")
        return
    label = m.get("label", MARKERS[m["kind"]])
    if not isinstance(label, str) or len(label) > 30:
        errs.append(f"{where}: marker label must be text up to 30 characters")
        return
    sc["_marker"] = {"kind": m["kind"], "label": label}


def running_sum(vals):
    out, tot = [], 0.0
    for v in vals:
        tot += v
        out.append(tot)
    return out


def unit_err(u, where, errs):
    if not isinstance(u, dict):
        errs.append(f"{where} must be an object like {{\"prefix\": \"₹\", \"suffix\": \" cr\"}}")
        return
    if u.get("style", "indian") not in UNIT_STYLES:
        errs.append(f"{where}: style must be one of {', '.join(UNIT_STYLES)}")
    sc = u.get("scale", 1)
    if not isinstance(sc, (int, float)) or sc <= 0:
        errs.append(f"{where}: scale must be a positive number (e.g. 1e9 to show billions)")
    dec = u.get("decimals", 0)
    if not isinstance(dec, int) or not 0 <= dec <= 3:
        errs.append(f"{where}: decimals must be 0-3")
    for k in ("prefix", "suffix"):
        if k in u and (not isinstance(u[k], str) or len(u[k]) > 12):
            errs.append(f"{where}: {k} must be short text")


def data_err(story, sc, where, errs, warns):
    if sc.get("csv"):
        path = os.path.normpath(os.path.join(story.get("_dir", "."), sc["csv"]))
        try:
            periods, series = read_csv(path)
        except (OSError, ValueError) as e:
            errs.append(f"{where}: could not read csv '{sc['csv']}': {e}")
            return
        sc.setdefault("periods", periods)
        sc.setdefault("series", series)
    periods, series = sc.get("periods"), sc.get("series")
    if not isinstance(periods, list) or not 2 <= len(periods) <= MAX_PERIODS:
        errs.append(f"{where}: 'periods' must list 2-{MAX_PERIODS} labels (years, months...)")
        return
    sc["periods"] = [str(p) for p in periods]
    if not isinstance(series, dict) or not 1 <= len(series) <= MAX_SERIES:
        errs.append(f"{where}: 'series' must map 1-{MAX_SERIES} names to lists of numbers")
        return
    clean = {}
    for name, vals in series.items():
        if not isinstance(vals, list) or len(vals) != len(periods):
            errs.append(f"{where}: series '{name}' has {len(vals) if isinstance(vals, list) else 0} values for "
                        f"{len(periods)} periods")
            continue
        nums = [num(v) for v in vals]
        if "bad" in nums:
            errs.append(f"{where}: series '{name}' has a value that is not a number (position {nums.index('bad') + 1})")
            continue
        if all(v is None for v in nums):
            errs.append(f"{where}: series '{name}' has no numbers")
            continue
        if any(v is not None and v < 0 for v in nums) and sc.get("type") == "race":
            errs.append(f"{where}: series '{name}' has a negative value; a bar race needs values of 0 or more")
            continue
        gaps = sum(v is None for v in nums)
        if gaps:
            warns.append(f"{where}: series '{name}' has {gaps} empty value(s); they are filled from the years around them")
        clean[str(name)] = fill(nums)
    sc["series"] = clean


def fill(vals):
    """Fill gaps by straight lines between known values; ends take the nearest known value."""
    known = [(i, v) for i, v in enumerate(vals) if v is not None]
    out = []
    for i in range(len(vals)):
        if vals[i] is not None:
            out.append(vals[i])
            continue
        before = [k for k in known if k[0] < i]
        after = [k for k in known if k[0] > i]
        if before and after:
            (a, va), (b, vb) = before[-1], after[0]
            out.append(va + (vb - va) * (i - a) / (b - a))
        else:
            out.append((before[-1] if before else after[0])[1])
    return out
