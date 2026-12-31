#!/usr/bin/env python3
"""Three facts the office page used to take from old lists, now checked each time (31 Dec 2026).

  steps()      Akhil's own steps, sorted: what he can do now, what waits for something else, what is finished or dropped (his_steps.json)
  shops()      which products have a pay page that takes money, read from the live pay pages
  readiness()  the launch readiness board (00-hq/launch/check.py), with its reasons in plain words

  python3 00-hq/office/facts.py           # prints all three
Public repo: names and counts only, nothing private is read or printed."""
import json, re, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://kalpalabs.dpdns.org"
SHOPS = "00-hq/site/netlify/functions"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def groups(s):
    return {i: (g, w["why"] if isinstance(w, dict) else w) for g in ("now", "later", "done") for i, w in s[g].items()}


def tidy(title):
    """A roadmap line cut to size: no e-mail address, and never cut in the middle of a word."""
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "your business email", title)
    return t if len(title) < 138 else t.rsplit(" ", 1)[0].rstrip(" ,(;:·") + "…"


def steps(road, root=ROOT):
    """One row per open step of his. A new C item nobody has sorted yet counts as 'now', so nothing can hide."""
    s = load(root / "00-hq/office/his_steps.json")
    group, order = groups(s), {i: n for n, i in enumerate(s["now"])}
    rows = [dict(id=r["id"], world=r["world"], title=s["now"].get(r["id"], {}).get("do") or tidy(r["title"]), group=group.get(r["id"], ("now", ""))[0], why=group.get(r["id"], ("now", "New, not sorted yet"))[1])
            for r in road if re.match(r"C\d", r["id"]) and r["status"] != "done"]
    rows += [dict(x, group="now") for x in s["extra"]]
    return sorted(rows, key=lambda r: ({"now": 0, "later": 1, "done": 2}[r["group"]], order.get(r["id"], 999)))


def page(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Kalpa Labs page check)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def shops(root=ROOT, read=page):
    """One row per product: can someone pay in India, and from abroad. An open page has a Pay button and no 'not yet' line."""
    found = {}
    for kind, path in (("_apps", "/apps/pay/"), ("_kits", "/kits/pay/")):
        for item, p in load(root / SHOPS / kind / "catalog.json")["items"].items():
            html = read(f"{SITE}{path}{item}/") if p.get("on_sale", True) else 'id="off"'
            if kind == "_apps" and p.get("on_sale") and "Pay for" not in html:
                raise ValueError(f"{item}: the pay page didn't open")
            name = re.sub(r"^Kalpa ", "", p["app_name"]) if kind == "_apps" else "Exam kits"
            row, abroad = found.setdefault(name, dict(name=name, india=False, abroad=False)), p.get("currency", "INR") != "INR"
            if 'id="off"' not in html and 'id="pay"' in html:
                row["abroad" if abroad else "india"] = True
    return sorted(found.values(), key=lambda r: (not (r["india"] or r["abroad"]), r["name"]))


def plain(check, group):
    """The check's own reason, in words he can use."""
    why = check["reason"]
    if why.startswith("not done: "):
        ids = why[10:].split(", ")
        over = [i for i in ids if group.get(i, ("",))[0] == "done"]
        left = [i + (f" ({group[i][1]})" if i in group else "") for i in ids if i not in over]
        return ". ".join(filter(None, ["Still open on the work list: " + "; ".join(left) if left else "", f"{', '.join(over)}: not needed any more, but this old rule still asks for {'it' if len(over) == 1 else 'them'}" if over else ""]))
    if why.startswith("env not set: "):
        return "Settings not saved yet: " + why[13:].replace("env not set: ", "")
    if check["kind"] == "smoke":
        return "Live page test, " + why.replace("no result", "not run yet")
    if check["kind"] == "cmd":
        return "Its own test fails: " + why.split(":")[0].split("/")[-1]
    if check["kind"] == "ci":
        return "The quality test on the main code: " + why.split(": ")[-1]
    return re.sub(r"^missing (?:\S+/)?(\S+)$", r"This file isn't in the code folder: \1", why)


def cut(t, n=420):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def readiness(root=ROOT, run=subprocess.run):
    out = run([sys.executable, str(root / "00-hq/launch/check.py"), "--json"], cwd=root, capture_output=True, text=True, timeout=300).stdout
    board, s = json.loads(out), load(root / "00-hq/office/his_steps.json")
    group = groups(s)
    for r in board["rows"]:
        bad = [plain(c, group) for c in r["checks"] if not c["ok"]]
        r["checks"] = [dict(kind="all", ok=False, reason=cut(". ".join(bad)))] if bad else []
    return board


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "00-hq/tools"))
    import roadmap_json
    rows = steps(roadmap_json.parse((ROOT / "00-hq/ROADMAP.md").read_text(encoding="utf-8")))
    print({g: sum(r["group"] == g for r in rows) for g in ("now", "later", "done")})
    b = readiness()
    print(b["generated_at"], f"{b['green']}/{b['total']} green", *(f"\n  {'ok ' if r['ok'] else 'no '} {r['id']} {r['label']}" + "".join(f": {c['reason']}" for c in r["checks"]) for r in b["rows"]))
    try:
        print(*(f"\n  {r['name']}: India {'open' if r['india'] else 'closed'}, abroad {'open' if r['abroad'] else 'closed'}" for r in shops()))
    except (OSError, ValueError, urllib.error.URLError) as e:
        print("pay pages not read:", e)
