#!/usr/bin/env python3
"""Akhil's 155 UI rules, checked on every product the way a customer's phone shows it (25 Dec 2026: "Use 155 rule as standard as
build every product including kalpalabs and work again"). Rules: rules.json. Products: products.json. Short text: ../UI-155.md.

  python3 00-hq/design/ui155/ui155.py --out /tmp/ui155 [--only qr photo]   # pictures at 390 px, score.json, score.md
  python3 00-hq/design/ui155/ui155.py --changed origin/main --out /tmp/ui155   # only the products this branch touches
  python3 00-hq/design/ui155/ui155.py --compare old/score.json --out /tmp/ui155 # exit 1 when a product misses a rule it met before
  python3 00-hq/design/ui155/ui155.py --root ../before --out /tmp/old           # score another checkout with these rules
  python3 00-hq/design/ui155/ui155.py --md                                 # rewrite ../UI-155.md from rules.json

Each rule on each product gets one answer: pass or miss (measured on the rendered page), "look" (a person or a model of another
family must judge it on the picture; eye.json holds those answers), or na (the product has no such moment, e.g. no form).
"look" is never counted as a pass. Build the products first (see .github/workflows/ui-155.yml).
"""
import argparse, collections, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RULES = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
PRODUCTS = json.loads((HERE / "products.json").read_text(encoding="utf-8"))
EYE = HERE / "eye.json"
LISTS = ["AI look", "App patterns", "Polish", "Transitions", "Micro-interactions", "Forms"]
MAX_HUES, MAX_RADII = 4, 4
# a sign in the product's own code that a pattern is there; no sign = miss, a sign = still to be looked at
SIGNS = {"ux-2": r"skel|aria-busy", "ux-3": r"palette|cmdk", "ux-6": r"localStorage|indexedDB|storage\.(local|sync)", "ux-7": r"debounce|clearTimeout",
         "ux-8": r"\.disabled\s*=|aria-disabled|busy|throttle", "ux-9": r"aria-invalid|setCustomValidity|role=.?alert", "ux-13": r"keydown",
         "ux-19": r"undo|confirm", "ux-20": r"onLine|[Rr]etry|[Tt]ry again",
         "motion-1": r"data-kl-tilt", "motion-2": r"data-kl-count|KlMotion\.count", "motion-3": r"[Cc]opied|KlMotion\.swap|data-swap", "motion-4": r"confetti",
         "motion-5": r"kl-m-plus|data-kl-plus", "motion-6": r"kl-m-icon-swap|aria-pressed", "motion-7": r"kl-m-check|KlMotion\.check|success", "motion-8": r"kl-m-avatars",
         "motion-9": r"kl-m-stack", "motion-10": r"KlMotion\.shake|shake", "motion-11": r"data-kl-clear|KlMotion\.clear|type=.?search", "motion-12": r"skel",
         "motion-13": r"data-kl-reveal|reveal", "motion-14": r"kl-m-shimmer|[Tt]hinking|typing", "motion-15": r"kl-m-organic|skel", "motion-16": r"kl-m-menu|role=.?menu|<details",
         "motion-17": r"KlMotion\.toast|toast", "motion-18": r"kl-m-like|data-kl-like|aria-pressed", "motion-19": r"kl-m-more", "motion-20": r"kl-m-box|kl-m-checkbox",
         "micro-1": r"kl-i-acc|<details|accordion", "micro-2": r"kl-i-bell|KlMicro\.ring", "micro-3": r"role=.?tab\b|ptab", "micro-6": r"MediaRecorder|getUserMedia",
         "micro-7": r"kl-m-like|data-kl-like", "micro-8": r"KlMicro\.undo|toast", "micro-10": r"draggable|move up|[Mm]oveUp", "micro-12": r"KlMicro\.undo|[Uu]ndo",
         "micro-13": r"kl-i-slide|data-kl-slide", "micro-14": r"typing|[Tt]hinking", "micro-15": r"data-kl-tilt", "micro-17": r"<progress|role=.?progressbar|progress",
         "micro-18": r"kl-i-streak|streak", "micro-19": r"palette|cmdk", "micro-20": r"kl-i-swipe|data-kl-swipe"}
POLISH = {"polish-3": "low-fps", "polish-7": "slashed-zero", "polish-11": "focus-ring", "polish-13": "thin-small-text", "polish-15": "vh-not-svh", "polish-17": "hang-quotes"}


def source(p, base=ROOT):
    """The product's own code as one text (no packages, tests or built files)."""
    out = []
    for s in p["src"]:
        path = base / s
        for f in [path] if path.is_file() else sorted(path.rglob("*")) if path.is_dir() else []:
            rel = str(f.relative_to(base))
            if f.is_file() and f.suffix in (".html", ".js", ".mjs", ".css", ".ts", ".tsx") and not re.search(r"node_modules|/vendor/|/dist/|/tests?/|\.test\.|/tools/|/examples/|/dev/|/research/", rel):
                out.append(f.read_text(encoding="utf-8", errors="replace"))
    return re.sub(r"<!--.*?-->|(?m:^|(?<=\s))/\*.*?\*/|(?m:^)\s*//[^\n]*", "", "\n".join(out), flags=re.S)  # a word in a comment is no proof


def code_id(p, base=ROOT):
    """Changes when the product's code changes, so an eye answer given on older pages is not used again."""
    return hashlib.sha256(source(p, base).encode()).hexdigest()[:16]


def real_404(f):
    """An empty file is not a page for a wrong address: it needs words and a way back."""
    t = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
    return "href=" in t and len(re.sub(r"<(script|style).*?</\1>|<[^>]+>|\s", "", t, flags=re.S)) > 20


def judge(p, seen, code, polish, form_fail, eye):
    """{rule id: [answer, why]} for one product. seen = {"probe": [per page], "slop": [findings], "has404": bool}."""
    out, slop = {}, collections.defaultdict(list)
    for f in seen["slop"]:
        slop[f["rule"]].append(f"{f['page']} {f['el'][:44]}{' (' + f['note'][:40] + ')' if f.get('note') else ''}")
    join = lambda k: [f"{pr['page']} {x}" for pr in seen["probe"] for x in pr.get(k) or []]
    for r in RULES["rules"]:
        i, moment = r["id"], PRODUCTS["moments"].get(r["id"])
        if r["list"] == "AI look" and i not in ("design-system-color", "design-system-radius", "cream-palette"):
            a = ["miss", "; ".join(slop[i][:3])] if slop[i] else ["pass", ""]
        elif i == "cream-palette":
            off = [f"{pr['page']} rgb({pr['page_colour']})" for pr in seen["probe"] if min(map(int, pr["page_colour"].split(","))) < 247]
            a = ["miss", "page is not white: " + ", ".join(off[:2])] if off else ["pass", ""]
        elif i == "design-system-color":
            n = max(pr["hues"] for pr in seen["probe"])
            a = ["miss", f"{n} colour families on one page (want {MAX_HUES} or fewer)"] if n > MAX_HUES else ["pass", ""]
        elif i == "design-system-radius":
            w = max((pr["radii"] for pr in seen["probe"]), key=len)
            a = ["miss", f"{len(w)} corner styles: {', '.join(w[:7])}"] if len(w) > MAX_RADII else ["pass", ""]
        elif r["list"] == "Forms" and not p.get("form"):
            a = ["na", "no form a customer sends"]
        elif i == "ux-4":
            a = ["na", "one page"] if p["kind"] == "page" and len(p["pages"]) == 1 else ["pass", ""] if all(pr["nav"] for pr in seen["probe"]) else ["miss", "no menu or tabs on " + ", ".join(pr["page"] for pr in seen["probe"] if not pr["nav"])]
        elif i == "ux-17":
            a = ["na", "opens inside Chrome"] if p["kind"] == "extension" else ["pass", ""] if seen["has404"] else ["miss", "no page for a wrong address"]
        elif i == "ux-18":
            bad = [f"{pr['page']} scrolls sideways {pr['sideways']}px" for pr in seen["probe"] if pr["sideways"] > 1] + [x + " (too small to tap)" for x in join("small")] + [x + " (phone zooms in)" for x in join("zoom")]
            a = ["miss", f"{len(bad)} places: " + "; ".join(bad[:3])] if bad else ["pass", ""]
        elif i == "form-7":
            bad = join("zoom")
            a = ["miss", "; ".join(bad[:3])] if bad else ["pass", ""]
        elif i == "polish-2":
            bad = [pr["page"] for pr in seen["probe"] if not pr["noindex"] and not (pr["og"] and pr["desc"] and pr["title"])]
            a = ["na", "opens inside Chrome"] if p["kind"] == "extension" else ["miss", "no share picture or description on " + ", ".join(bad)] if bad else ["pass", ""]
        elif i == "polish-5":
            a = ["miss", "; ".join(join("wrapped")[:3])] if join("wrapped") else ["pass", ""]
        elif i == "polish-12":
            bad = [f"{pr['page']} by {pr['sideways']}px" for pr in seen["probe"] if pr["sideways"] > 1]
            a = ["miss", "; ".join(bad)] if bad else ["pass", ""]
        elif i in POLISH:
            a = ["miss", polish[POLISH[i]]] if polish.get(POLISH[i]) else ["pass", ""]
        elif r["list"] == "Forms" and r["check"] == "test":
            a = ["miss", form_fail[0]] if form_fail else ["pass", ""]
        elif r["list"] in ("Transitions", "Micro-interactions") and moment not in p["moments"]:
            a = ["na", "no such moment here"]
        elif i in SIGNS:
            a = ["look", "found in its code"] if re.search(SIGNS[i], code) else ["miss", "nothing in its code does this"]
        else:
            a = ["look", ""]
        if a[0] == "look" and i in (eye.get(p["id"]) or {}):  # judged on the picture; never overrides a measured answer
            a = eye[p["id"]][i]
        out[i] = a
    return out


def polish_misses(p, base=ROOT):
    """{check: first hit} from the machine polish check (00-hq/design/polishcheck.mjs), for this product's own files."""
    r = subprocess.run(["node", str(HERE / "polish_files.mjs"), *p["src"]], cwd=base, capture_output=True, text=True, timeout=60)
    try:
        return json.loads(r.stdout)
    except ValueError:  # a broken checker is neither a pass nor a miss: stop and say so
        raise SystemExit(f"{p['name']}: the polish check did not run: {(r.stderr or r.stdout)[-300:]}") from None


def form_misses(p, base=ROOT):
    r = subprocess.run([sys.executable, "00-hq/tools/form_check.py"], cwd=base, capture_output=True, text=True, timeout=60)
    if "forms checked" not in r.stdout:
        raise SystemExit(f"{p['name']}: the form check did not run: {(r.stderr or r.stdout)[-300:]}")
    return [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL") and any(s in ln for s in p["paths"] + p["src"])]


def folder(p, base=ROOT):
    """The folder to serve. A product that lives under our main site (its CSS is at /kui/, /tap.css...) is laid over the site, as on
    the live server; scoring it alone would show it with no styles."""
    if not p.get("mount"):
        return base / p["root"]
    tmp = Path(tempfile.mkdtemp(prefix="ui155-"))
    for e in (base / "00-hq/site").iterdir():
        if e.name != p["mount"]:
            (tmp / e.name).symlink_to(e)
    shutil.copytree(base / p["root"], tmp / p["mount"], ignore=shutil.ignore_patterns("node_modules"))
    if not (tmp / p["mount"] / "tokens.css").exists():
        shutil.copy(base / "00-hq/design/tokens.css", tmp / p["mount"] / "tokens.css")
    return tmp


def look(p, out, launch, base=ROOT):
    """Open every page of one product: pictures, the phone probe and the 63 "AI look" rules."""
    sys.path.insert(0, str(HERE.parent / "kui"))
    import slopcheck
    root = folder(p, base)
    srv, url = slopcheck.serve(root)
    seen = {"probe": [], "slop": [], "has404": real_404(root / "404.html")}
    probe, shots = (HERE / "probe.js").read_text(encoding="utf-8"), out / "shots" / p["id"]
    shots.mkdir(parents=True, exist_ok=True)
    for page in p["pages"]:
        name = re.sub(r"[^a-z0-9]+", "-", page.lower()).strip("-") or "home"
        br = launch()
        try:
            pg = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme="light", device_scale_factor=2).new_page()
            if p["kind"] == "extension":
                pg.add_init_script(path=str(HERE / "chrome_stub.js"))
            pg.goto(url + page, wait_until="load", timeout=30000)
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(shots / f"{name}-first.jpg"), type="jpeg", quality=80)
            pg.screenshot(path=str(shots / f"{name}-full.jpg"), type="jpeg", quality=60, full_page=True, scale="css")
            d = pg.evaluate(probe)
            d["page_colour"], d["page"] = d["page"], page
            seen["probe"].append(d)
        finally:
            br.close()

        opened = []

        def ctx(width, scheme):
            for b in opened:
                b.close()
            opened[:] = [launch()]
            c = opened[0].new_context(viewport={"width": width, "height": 844 if width < 600 else 900}, color_scheme=scheme, is_mobile=width < 600, has_touch=width < 600)
            if p["kind"] == "extension":
                c.add_init_script(path=str(HERE / "chrome_stub.js"))
            return c
        for f in slopcheck.check_page(ctx, url + page, page):
            if not f["view"].endswith("dark") and not (p["kind"] == "extension" and f["rule"] == "script-error"):
                seen["slop"].append({**f, "page": page})  # white pages are his rule, so dark is not scored
        opened[0].close()
    srv.shutdown()
    return seen


def tally(answers):
    c = collections.defaultdict(collections.Counter)
    for r in RULES["rules"]:
        c[r["list"]][answers[r["id"]][0]] += 1
    return c


def table(score):
    head = "| Product | " + " | ".join(LISTS) + " | Pass | Miss | To look at |\n|" + "---|" * (len(LISTS) + 4)
    rows = []
    for p in PRODUCTS["products"]:
        if p["id"] not in score:
            continue
        c = tally(score[p["id"]])
        t = sum(c.values(), collections.Counter())
        rows.append(f"| {p['name']} | " + " | ".join(f"{c[x]['pass']} / {c[x]['miss']}" for x in LISTS) + f" | {t['pass']} | {t['miss']} | {t['look']} |")
    return "Each list shows pass / miss.\n\n" + head + "\n" + "\n".join(rows)


def worse(score, base, state=None, before=None):
    """What stops a change: a rule a product met before and misses now (or that no longer applies, because the page or form was
    taken away), a product that no longer builds, and every miss of a product that is new. state/before: {product: "broken" or
    "absent"} for what could not be scored now and before."""
    state, before, out = state or {}, before or {}, []
    for p in list(base) + [x for x in state if x not in base]:
        if p in state and (p in base or before.get(p) == "absent" and state[p] == "broken"):
            out.append(f"{p}: " + ("does not build" if state[p] == "broken" else "is gone"))
    for p in score:
        if p not in base and before.get(p) == "broken":
            continue  # it did not build before either way: nothing to compare with
        for r in RULES["rules"]:
            now, was = score[p][r["id"]], (base.get(p) or {}).get(r["id"], ["pass"])[0]
            if now[0] == "miss" and was in ("pass", "na"):
                out.append(f"{p}: rule {r['n']} {r['title']}: {now[1] or 'missed'}")
            elif now[0] == "na" and was == "pass" and p in base:
                out.append(f"{p}: rule {r['n']} {r['title']}: it met this before, and now the part it is about is gone ({now[1]})")
    return out


def markdown():
    out = ["# The Kalpa UI standard: 155 rules", "", "Made by `ui155/ui155.py --md` from `ui155/rules.json`; change the rule there. " + RULES["said"], "",
           "When two rules clash, Akhil's own words win: " + "; ".join(RULES["wins"]) + ".", "",
           "**test** = measured on the page. **eye** = judged on a 390 px phone picture by a person or a model of another family than the maker's.", ""]
    for name in LISTS:
        mine = [r for r in RULES["rules"] if r["list"] == name]
        out += [f"## {name} ({len(mine)})", "", "| No. | Rule | What it means here | Check |", "|---|---|---|---|"]
        out += [f"| {r['n']} | {r['title']} | {r['rule']} | {r['check']}: {r['how'].replace('|', '/')} |" for r in mine] + [""]
    return "\n".join(out)


def changed(ref, base=ROOT):
    names = subprocess.run(["git", "diff", "--name-only", f"{ref}...HEAD"], cwd=base, capture_output=True, text=True, check=True).stdout.split()
    if any(n.startswith("00-hq/design/ui155/") or n == "00-hq/design/tokens.css" for n in names):
        return [p["id"] for p in PRODUCTS["products"]]
    return [p["id"] for p in PRODUCTS["products"] if any(n.startswith(tuple(p["paths"])) for n in names)]


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, default=Path("/tmp/ui155")); a.add_argument("--only", nargs="*"); a.add_argument("--changed")
    a.add_argument("--compare", type=Path); a.add_argument("--root", type=Path, default=ROOT); a.add_argument("--md", action="store_true"); a.add_argument("--which", metavar="REF")
    a.add_argument("--chromium", default=os.environ.get("SLOPCHECK_CHROMIUM"))
    a = a.parse_args(argv)
    if a.md:
        (HERE.parent / "UI-155.md").write_text(markdown(), encoding="utf-8")
        return 0
    if a.which:
        print(*changed(a.which))
        return 0
    base = a.root.resolve()
    own = base / HERE.relative_to(ROOT) / "products.json"
    if base != ROOT and own.is_file():  # an older checkout is scored by its own list, so a change can't edit its page off both
        PRODUCTS.update(json.loads(own.read_text(encoding="utf-8")))
    pick = changed(a.changed) if a.changed else a.only or [p["id"] for p in PRODUCTS["products"]]
    from playwright.sync_api import sync_playwright
    eye = json.loads(EYE.read_text(encoding="utf-8")) if EYE.exists() else {}
    (path := a.out / "score.json").parent.mkdir(parents=True, exist_ok=True)
    score, state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}, {}
    with sync_playwright() as pw:
        kw = {"args": ["--no-sandbox", "--font-render-hinting=none"], **({"executable_path": a.chromium} if a.chromium else {})}
        for p in PRODUCTS["products"]:
            if p["id"] not in pick:
                continue
            if not (base / p["root"]).is_dir():  # no pages to open
                state[p["id"]] = "broken" if any((base / s).exists() for s in p["src"]) else "absent"
                score.pop(p["id"], None)
                print(f"{p['name']}: {state[p['id']]}, not scored")
                continue
            seen = look(p, a.out, lambda: pw.chromium.launch(**kw), base)
            score[p["id"]] = judge(p, seen, source(p, base), polish_misses(p, base), form_misses(p, base) if p.get("form") else [],
                                   {p["id"]: eye[p["id"]].get("rules")} if (eye.get(p["id"]) or {}).get("code") == code_id(p, base) else {})
            t = sum(tally(score[p["id"]]).values(), collections.Counter())
            print(f"{p['name']}: {t['pass']} pass, {t['miss']} miss, {t['look']} to look at, {t['na']} do not apply")
    path.write_text(json.dumps(score, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.out / "score.md").write_text(table(score) + "\n", encoding="utf-8")
    (a.out / "state.json").write_text(json.dumps(state), encoding="utf-8")
    if a.compare:
        was = a.compare.with_name("state.json")
        bad = worse({k: v for k, v in score.items() if k in pick}, {k: v for k, v in json.loads(a.compare.read_text(encoding="utf-8")).items() if k in pick},
                    state, json.loads(was.read_text(encoding="utf-8")) if was.exists() else {})
        print("\n".join(["Rules this change breaks:"] + ["- " + b for b in bad]) if bad else "No rule got worse.")
        return int(bool(bad))
    return 0


if __name__ == "__main__":
    sys.exit(main())
