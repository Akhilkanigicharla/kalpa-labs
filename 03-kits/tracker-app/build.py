#!/usr/bin/env python3
"""
A368 tracker v2: one offline, installable phone app (PWA) per exam -> dist/<id>/.

Reads (read-only):
  ../exam-kits/exams/*.json   the 27 sold kits (syllabus by paper and section)
  ../exam-kits/dates.json     official dates (each row has its official https source)
  ../engine/exams/*.yaml      the engine kits; richer syllabus with Telugu topic names and CONFIRMED dates.
                              Same exam in both (tgpsc-group2 = tgpsc-group-2): the YAML syllabus wins, the JSON id stays.
                              YAML-only exams (gate-2027-cs) get their own app.
Writes dist/<id>/ = web/* + tokens.css + kit.json + manifest.webmanifest + manual.json (+ sw.js with a content-hash version),
plus dist/index.html (pick your exam), dist/404.html and dist/_headers for the host.
Only dates with an official https source reach the app; nothing is guessed. No network.

  python3 03-kits/tracker-app/build.py [--only tgpsc-group-2] [--out DIR]
"""
import argparse, hashlib, html, json, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
KITS = HERE.parent
WEB = HERE / "web"
DIST = HERE / "dist"
TOKENS = KITS.parent / "00-hq" / "design" / "tokens.css"
MANUAL = KITS / "manual" / "content.json"     # A369 how-to-use manual (one source for the app screen and the PDFs)
CONTACT = KITS / "manual" / "contact.json"    # support email + channel link, one config for the app and the PDFs
TELUGU_FIRST = re.compile(r"^(tgpsc|appsc|tslprb|ts|tg|ap)-")   # TS/AP kits open in Telugu (still changeable)
EMAIL = re.compile(r"^[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,180}\.[A-Za-z]{2,24}$")
sys.path.insert(0, str(KITS / "engine"))
import kit_engine as ke  # noqa: E402  (engine loader + validator, unchanged)

HTTPS = re.compile(r"^https://[a-z0-9.-]+\.[a-z]{2,}(/\S*)?$", re.I)
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
EXAM = re.compile(r"\bexam|\bcbt\b|\bprelims?\b|\bmains\b|\bpaper\b|\btest\b|\btier\b", re.I)
NOT_EXAM = re.compile(r"^\W*(admit|hall ticket|answer key|key|result|apply|application|online application|notification|last date|registration|fee)|\bwindow (ends|closes)\b", re.I)   # a window's end is not an exam day
MOCKS = HERE.parent / "exam-kits" / "mocks"
SHELL = ["index.html", "404.html", "app.css", "core.js", "app.js", "labels.json", "sw.js", "icon.svg", "tap.css", "tap.js"]  # tap.*: Kalpa tap feedback


def norm(i):
    return i.replace("-", "")


def tid(sub, topic):
    return "t" + hashlib.sha1(f"{sub}|{topic}".encode("utf-8")).hexdigest()[:10]


# Day-size parts: a long official line is cut into parts the student can study in one sitting. Cuts fall only on a
# separator that is already in the official text and never inside brackets; joining the parts gives the line back
# character for character (tests/test_app.py checks every kit). Size is a proxy for work: no official document gives hours.
PART_MAX, PART_TARGET, PART_MIN = 220, 180, 60
_NO_STOP = re.compile(r"(?:\b(?:e\.g|i\.e|etc|viz|vs|Dr|Mr|Mrs|Sri|Smt|St|No|Nos|Art|Sec|cf|Prof|Jr|Sr|[A-Za-z]|\d+))$")


_RANGE_L, _RANGE_R = re.compile(r"(?:\d|\b[IVXLC]{1,4})$"), re.compile(r"(?:\d|[IVXLC]{1,4}\b)")


def _cuts(text):
    """(index, rank) where a new part may start. Rank 1: after '; ', or after ', ' when a capital follows. Rank 2: after
    another comma, after a full stop that ends a sentence, or before ' - ' / ' – ' (the dash stays with what it
    introduces). Rank 3: after a comma inside brackets."""
    out, depth = [], 0
    for i, ch in enumerate(text):
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        elif ch == " " and 0 < i < len(text) - 1 and text[i + 1] != " ":
            prev, nxt = text[i - 1], text[i + 1]
            if depth:                                                # inside brackets: only between list items, and only as a last resort
                if prev == ",":
                    out.append((i + 1, 3))
            elif prev in ",;":
                if not nxt.isdigit():                                # "15 August, 1947" stays together
                    out.append((i + 1, 1 if prev == ";" or nxt.isupper() or not nxt.isascii() else 2))   # a capital usually opens a new item; "air, water and soil" is a last choice
            elif prev == "." and nxt.isupper() and not _NO_STOP.search(text[:i - 1]):
                out.append((i + 1, 2))
            elif nxt in "-–" and text[i + 2:i + 3] == " " and not _RANGE_L.search(text[:i]) and not _RANGE_R.match(text[i + 3:]):
                out.append((i + 1, 2))                               # not inside "1857 – 1947" or "Classes VI - X"
    return out


def split_parts(text):
    """The official line as a list of parts; one part when it is short or has nowhere safe to cut."""
    if len(text) <= PART_MAX:
        return [text]
    cuts, parts, start = _cuts(text), [], 0
    while len(text) - start > PART_MAX:
        n = -(-(len(text) - start) // PART_TARGET)                  # parts still to make, so the last one is not a stub
        ideal = start + (len(text) - start) / n
        ok = [(c, r) for c, r in cuts if c - start >= PART_MIN and len(text) - c >= PART_MIN]
        near = [(c, r) for c, r in ok if c - start <= PART_MAX]
        pool = [c for c, r in near if r == 1] or [c for c, r in near if r == 2] or [c for c, r in near] or [c for c, r in ok if r < 3][:1]
        if not pool:
            break
        cut = min(pool, key=lambda c: abs(c - ideal))
        parts.append(text[start:cut]); start = cut
    parts.append(text[start:])
    return parts


def part_head(text):
    """A few lead words of the whole line, so 'Part 3 of 7' keeps its context."""
    for sep in (r":\s", r"\s[–-]\s", r",\s"):                    # "Child – Development and Learning: ..." keeps the whole heading
        m = re.match(r"^(.{3,60}?)" + sep, text)
        if m:
            return m.group(1).strip()
    cut = text[:48].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-–") + "…"


def date_row(date, event, source, event_te="", paper=None, sub=None):
    """paper/sub (optional): the row belongs to one paper (index) and, inside it, to the sections whose name holds `sub`
    (TG TET Jan 2027: Paper I on 3 and 5 Jan, Paper II Social Studies on 4 Jan, Maths & Science on 6-7 Jan). The app
    drops such a row for a student who left that paper or section out, so the countdown is to their own paper."""
    if not (isinstance(date, str) and ISO.match(date) and HTTPS.match(str(source or ""))):
        return None
    row = {"date": date, "event": str(event)[:120], "event_te": str(event_te or "")[:120], "source": source, "exam": bool(EXAM.search(str(event))) and not NOT_EXAM.search(str(event))}
    if isinstance(paper, int) and paper >= 0:
        row["paper"] = paper
        if sub:
            row["sub"] = str(sub)[:40]
    return row


def from_yaml(d):
    subjects = [{"en": s["name"], "te": s.get("name_te", "")} for s in d["subjects"]]
    topics = [{"sub": i, "en": t["en"], "te": t.get("te", "")} for i, s in enumerate(d["subjects"]) for t in s["topics"]]
    dates = [date_row(k.get("date"), k["event"], k.get("source"), k.get("event_te")) for k in d["key_dates"] if k.get("status") == "CONFIRMED"]
    return subjects, topics, [x for x in dates if x], {"perDay": d["plan"]["topics_per_day"], "revision": d["plan"]["revision_days"]}


def from_json(e):
    secs = [(p["name"], s) for p in e["papers"] for s in p["sections"]]
    names = [s["name"] for _, s in secs]
    subjects = [{"en": s["name"] if names.count(s["name"]) == 1 else f"{s['name']} · {p}", "te": str(s.get("name_te", ""))} for p, s in secs]
    te = e.get("topics_te") or {}                                 # optional Telugu topic text, keyed by the English line
    lost = set(te) - {t for _, s in secs for t in s["topics"]}
    if lost:
        raise SystemExit(f"{e['id']}: topics_te for lines that do not exist: {sorted(lost)[:3]}")
    det = e.get("topics_detail") or {}                            # optional study sub-topics for an official line (EN + TE)
    lost = set(det) - {t for _, s in secs for t in s["topics"]}
    if lost:
        raise SystemExit(f"{e['id']}: topics_detail for lines that do not exist: {sorted(lost)[:3]}")
    topics = []
    for i, (_, s) in enumerate(secs):
        for t in s["topics"]:
            rows = [x for x in det.get(t, []) if str(x.get("en", "")).strip()]
            if not rows:
                topics.append({"sub": i, "en": t, "te": str(te.get(t, ""))})
                continue
            for pi, x in enumerate(rows, 1):                        # each sub-topic is one portion of the official line
                topics.append({"sub": i, "en": str(x["en"]), "te": str(x.get("te", "")), "line": t, "line_te": str(te.get(t, "")), "pi": pi, "pn": len(rows)})
    return subjects, topics


def link(title, url, **more):
    """One outside link for the app: https only, short title."""
    if not (isinstance(url, str) and HTTPS.match(url) and title):
        return None
    return dict({"t": str(title)[:140], "u": url}, **more)


def extras(e, y, subjects):
    """What makes the app more than a checklist: marks per paper, the target score, free links and the exam guide.
    Everything comes from the kit JSON (checked facts); nothing is made up here."""
    papers = [{"en": p["name"], "te": p.get("name_te", ""), "m": int(p.get("marks") or 0) or sum(int(x.get("marks") or 0) for x in p["sections"])} for p in e["papers"]]   # a paper with either/or sections states its own total
    marks = {x["name"]: int(x.get("marks") or 0) for p in e["papers"] for x in p["sections"]}
    if y:   # YAML subjects carry "Paper II"; the JSON paper is "Paper II: History, Polity & Society"
        for sub, ys in zip(subjects, y["subjects"]):
            lab = str(ys.get("paper", ""))
            sub["p"] = next((i for i, p in enumerate(papers) if lab and (p["en"] == lab or p["en"].startswith(lab + ":"))), -1)
            sub["m"] = marks.get(ys["name"]) or marks.get(ys["name"].split(" · ", 1)[-1], 0)   # "Paper II · I. …" names the JSON section "I. …"
    else:
        i = 0
        for pi, p in enumerate(e["papers"]):
            for x in p["sections"]:
                subjects[i]["p"] = pi; subjects[i]["m"] = int(x.get("marks") or 0); i += 1
    r = e.get("resources") or {}
    res = {"papers": [x for x in (link(m.get("title"), m.get("url"), te=str(m.get("title_te", ""))[:160]) for m in r.get("mocks", [])) if x],
           "channels": [x for x in (link(c.get("title") or c.get("name"), c.get("url"), s=str(c.get("subject", ""))[:80], s_te=str(c.get("subject_te", ""))[:80]) for c in r.get("channels", [])) if x],
           "read": [x for x in (link(c.get("title"), c.get("url"), te=str(c.get("title_te", ""))[:140], p=str(c.get("paper", ""))[:20]) for c in r.get("read", [])) if x]}
    g = e.get("guide") or {}
    guide = [{"en": str(sec.get("h", ""))[:80], "te": str(sec.get("h_te", ""))[:80],
              "items": [{"en": str(it.get("en", ""))[:400], "te": str(it.get("te", ""))[:400]} for it in sec.get("items", [])]} for sec in g.get("sections", [])]
    tp = e.get("target_pct")
    return {"papers": papers, "res": res, "guide": guide, "guide_checked": str(g.get("checked", "")), "pattern": str(e.get("pattern", ""))[:500],
            "target": tp if isinstance(tp, (int, float)) and 0 < tp <= 100 else 0}


def exams():
    """Every app to build: the 27 JSON kits (YAML syllabus where the same exam exists) + YAML-only exams."""
    yml = {}
    for f in ke.exam_files():
        d = ke.load(f); errs = ke.validate(d)
        if errs:
            raise SystemExit(f"{f.name}: " + "; ".join(errs))
        if d.get("same_as"):   # shop-only file for an exam the app already serves from its JSON kit (upsc-cse-2027 -> upsc-cse): no second app
            continue
        yml[norm(d["id"])] = d
    rows = json.loads((KITS / "exam-kits" / "dates.json").read_text(encoding="utf-8"))
    out = []
    for p in sorted((KITS / "exam-kits" / "exams").glob("*.json")):
        e = json.loads(p.read_text(encoding="utf-8"))
        y = yml.pop(norm(e["id"]), None)
        if y:
            subjects, topics, dates, plan = from_yaml(y)
        else:
            (subjects, topics), dates, plan = from_json(e), [], {"perDay": 2, "revision": [1, 3, 7, 21]}
        out.append({"id": e["id"], "short": e["name"], "name": e["name"], "name_te": e.get("name_te", ""), "body": e["body"], "official": e["official_url"],
                    "subjects": subjects, "topics": topics, "dates": dates, "plan": plan, "checked": e.get("checked", ""), **extras(e, y, subjects)})
    for y in yml.values():
        subjects, topics, dates, plan = from_yaml(y)
        out.append({"id": y["id"], "short": y["short"], "name": y["name"], "name_te": y.get("name_te", ""), "body": y["body"], "official": y["official_site"],
                    "subjects": subjects, "topics": topics, "dates": dates, "plan": plan, "checked": y["checked_on"],
                    **extras({"papers": [], **{f: y[f] for f in ("guide", "resources") if f in y}}, None, subjects)})   # a YAML-only kit keeps its guide and links in the YAML
    for k in out:   # dates.json rows: same exam id, or the exam family (gate-2027 -> gate-2027-cs)
        own_exam_days = any(x["exam"] for x in k["dates"])
        for r in rows:
            same = r.get("exam") == k["id"]
            if same or k["id"].startswith(str(r.get("exam")) + "-"):
                x = date_row(r.get("date"), r.get("event", ""), r.get("source"), paper=r.get("paper"), sub=r.get("sub"))
                if x and (same or not (own_exam_days and x["exam"])):   # a paper's own exam days beat the family's (GATE CS: 6-7 Feb only)
                    k["dates"].append(x)
        k["dates"] = sorted({(x["date"], x["exam"] or x["event"]): x for x in reversed(k["dates"])}.values(), key=lambda x: x["date"])   # one row per exam day (the first source wins)
        k["dates"] = windows(k["dates"])
    return out


def windows(dates):
    """Exam days with the same wording (GATE: one session per paper on 6 days) become one row with an end date."""
    out = []
    for x in dates:
        if out and x["exam"] and out[-1]["exam"] and out[-1]["event"] == x["event"]:
            out[-1]["end"] = x["date"]
        else:
            out.append(dict(x))
    return out


def contact():
    c = json.loads(CONTACT.read_text(encoding="utf-8"))
    mail, chan = str(c.get("support_email") or "").strip(), str(c.get("channel_link") or "").strip()
    if mail and not EMAIL.match(mail):
        raise SystemExit(f"contact.json: support_email is not an email: {mail!r}")
    if chan and not HTTPS.match(chan):
        raise SystemExit(f"contact.json: channel_link must be an https link: {chan!r}")
    return {"email": mail, "channel": chan}


def fill_line(line, soon, c):
    """[support contact] -> [[mailto:...]] (the app draws a mail link); a [channel link] line -> 'coming soon' until the channel exists."""
    if "[channel link]" in line:
        line = line.replace("[channel link]", c["channel"]) if c["channel"] else soon
    return line.replace("[support contact]", f"[[mailto:{c['email']}]]") if c["email"] else line


def manual_json(man, c):
    out = {}
    for lang, m in man.items():
        secs = [{**x, "items": [{**it, "lines": [fill_line(l, m["channel_soon"], c) for l in it["lines"]]} for it in x["items"]]} for x in m["sections"] if x.get("app")]
        out[lang] = {**m, "sections": secs}
    return out


def memory(kid):
    """Checked 'how to remember it' notes for one exam (exam-kits/memory/<id>.json), keyed by the topic's English name."""
    f = KITS / "exam-kits" / "memory" / f"{kid}.json"
    if not f.exists():
        return {}
    out = {}                                                           # several notes may sit on one official item: shown one after another
    for n in json.loads(f.read_text(encoding="utf-8"))["notes"]:
        m = out.setdefault(n["topic"], {"en": [], "te": []})
        m["en"].append(str(n["en"])[:400]); m["te"].append(str(n.get("te", ""))[:400])
    return {k: {"en": "\n\n".join(v["en"]), "te": "\n\n".join(x for x in v["te"] if x)} for k, v in out.items()}


def exam_flags(pattern):
    """How the paper is taken, read from the kit's checked pattern line. Unknown or mixed stays unknown, so the app says nothing it cannot back."""
    p = pattern or ""
    omr = bool(re.search(r"\bOMR\b", p))
    cbt = bool(re.search(r"\bCBT\b|computer-based|online (?:test|exam)", p, re.I))
    none = bool(re.search(r"no negative", p, re.I))
    cut = bool(re.search(r"[−-]\s?(?:0\.\d+|1/3|1)\s+per wrong|wrong answer[^.]*costs one fourth", p))
    return {"omr": omr, "cbt": cbt, "neg": 0 if none and not cut else 1 if cut and not none else -1}


def official_checked(kid):
    """True when the kit was rebuilt from its official document (the saved text is in research/official/).
    Only then may the app give advice that depends on the exam's rules (OMR or computer, marks for wrong answers)."""
    names = (kid + "-", kid.replace("group-", "group") + "-")
    return any(f.name.startswith(names) for f in (KITS / "research" / "official").glob("*.txt"))


# Kits whose papers are alternatives: the app asks "Which papers are you taking?" so the plan counts only those.
# TS DSC School Assistant: one subject of six (+ the common parts). TET / CTET: Paper I, Paper II or both.
# SSC CGL: Tier-II Paper-II (Statistics) is only for the statistical posts.
PICK = {"ts-dsc-sa", "tg-tet", "ctet", "ap-tet", "ssc-cgl"}


def kit_json(k):
    mem = memory(k["id"])
    lost = set(mem) - {t.get("line", t["en"]) for t in k["topics"]}
    if lost:
        raise SystemExit(f"{k['id']}: memory notes for topics that do not exist: {sorted(lost)[:3]}")
    ids, topics, moved = set(), [], {}
    for t in k["topics"]:
        sub = k["subjects"][t["sub"]]["en"]
        if t.get("line"):                                            # a sub-topic of an official line (topics_detail)
            i = tid(sub, f"{t['line']}#{t['pi']}")
            if i in ids:
                raise SystemExit(f"{k['id']}: duplicate topic '{t['line']}#{t['pi']}'")
            ids.add(i); moved.setdefault(tid(sub, t["line"]), []).append(i)   # a tick saved on the whole line moves to its sub-topics
            row = {"id": i, "n": len(topics) + 1, "sub": t["sub"], "en": t["en"], "part": [t["pi"], t["pn"]], "head": t["line"]}
            if t["line_te"]:
                row["head_te"] = t["line_te"]
            topics.append({**row, **({"te": t["te"]} if t["te"] else {}), **({"mem": mem[t["line"]]} if t["line"] in mem else {})})
            continue
        parts = [t["en"]] if t["te"] else split_parts(t["en"])        # a line with Telugu text stays whole; a note goes on every portion
        for pi, part in enumerate(parts, 1):
            i = tid(sub, t["en"] if len(parts) == 1 else f"{t['en']}#{pi}")
            if i in ids:
                raise SystemExit(f"{k['id']}: duplicate topic '{t['en']}'")
            ids.add(i)
            row = {"id": i, "n": len(topics) + 1, "sub": t["sub"], "en": part.strip().rstrip(",;").lstrip("–-").strip() if len(parts) > 1 else part}
            if len(parts) > 1:
                row["part"] = [pi, len(parts)]; row["head"] = part_head(t["en"])
            topics.append({**row, **({"te": t["te"]} if t["te"] else {}), **({"mem": mem[t["en"]]} if t["en"] in mem else {})})
    out = {"id": k["id"], "short": k["short"], "name": k["name"], "name_te": k["name_te"], "body": k["body"], "official": k["official"],
            "lang": "te" if TELUGU_FIRST.match(k["id"]) else "en", "contact": contact()["email"],
            "checked": k["checked"], "plan": k["plan"], "subjects": k["subjects"], "topics": topics, "dates": k["dates"],
            "papers": k.get("papers", []), "res": k.get("res", {"papers": [], "channels": [], "read": []}), "guide": k.get("guide", []),
            "guide_checked": k.get("guide_checked", ""), "pattern": k.get("pattern", ""), "target": k.get("target", 0),
            "x": exam_flags(k.get("pattern", "") if official_checked(k["id"]) else ""),
            "pick": k["id"] in PICK and len(k.get("papers", [])) > 1, **({"moved": moved} if moved else {})}
    mf = HERE / "moved" / f"{k['id']}.json"                            # old ids from an earlier syllabus layout (saved work moves over)
    if mf.exists():
        extra = json.loads(mf.read_text(encoding="utf-8"))["moved"]
        live = {t["id"] for t in topics}
        bad = [v for vs in extra.values() for v in vs if v not in live]
        if bad:
            raise SystemExit(f"{k['id']}: moved/ points at ids that do not exist: {bad[:3]}")
        out["moved"] = {**extra, **out.get("moved", {})}
    return out


def manifest(k):
    return {"name": f"{k['short']} study tracker", "short_name": k["short"][:12], "description": f"{k['short']}: today's topics, revisions, streak, progress and mock tests. Works offline.",
            "lang": "en", "id": "./", "start_url": "./", "scope": "./", "display": "standalone", "orientation": "portrait",
            "background_color": "#F2EEE3", "theme_color": "#1D3A25", "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}]}


def build_one(k, out):
    o = out / k["id"]
    if o.exists():
        shutil.rmtree(o)
    (o / "fonts").mkdir(parents=True)
    for f in SHELL:
        shutil.copy2(WEB / f, o / f)
    for f in (WEB / "fonts").iterdir():
        shutil.copy2(f, o / "fonts" / f.name)
    shutil.copy2(TOKENS, o / "tokens.css")
    page = (o / "index.html").read_text(encoding="utf-8").replace("{{SHORT}}", html.escape(k["short"]))
    (o / "index.html").write_text(page, encoding="utf-8")
    kit = kit_json(k)
    tests = []                                                         # practice papers made for this exam (exam-kits/mocks/<id>-*.json)
    for f in sorted(MOCKS.glob(f"{k['id']}-*.json")):
        pp = json.loads(f.read_text(encoding="utf-8"))
        if pp.get("exam") != k["id"] or not pp.get("questions"):
            raise SystemExit(f"{f.name}: not a practice paper for {k['id']}")
        name = f"test-{pp['id']}.json"
        (o / name).write_text(json.dumps(pp, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tests.append({"id": pp["id"], "file": name, "n": len(pp["questions"]), "minutes": pp["minutes"], "title": pp["title"]})
    if tests:
        kit["tests"] = tests
    # Fingerprints for live updates: rev = everything the student sees, trev = the topic list (a change there needs a refresh).
    kit["trev"] = hashlib.sha1(json.dumps([[t["id"], t["en"], t.get("te", "")] for t in kit["topics"]], ensure_ascii=False).encode()).hexdigest()[:10]
    kit["rev"] = hashlib.sha1(json.dumps(kit, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]
    (o / "kit.json").write_text(json.dumps(kit, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # live.json: the small file a phone asks for when it is online (never cached, see sw.js and _headers).
    live = {"v": 1, "id": kit["id"], "rev": kit["rev"], "trev": kit["trev"], "checked": kit["checked"],
            "dates": [{a: b for a, b in d.items() if a in ("date", "event", "event_te", "source", "exam", "end", "paper", "sub") and b not in ("", None)} for d in kit["dates"]]}
    (o / "live.json").write_text(json.dumps(live, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (o / "manifest.webmanifest").write_text(json.dumps(manifest(k), ensure_ascii=False, indent=1), encoding="utf-8")
    man = json.loads(MANUAL.read_text(encoding="utf-8"))   # A369 "How to use" screen: the manual's app sections, offline
    (o / "manual.json").write_text(json.dumps(manual_json(man, contact()), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    hsh = hashlib.sha1(b"".join(p.read_bytes() for p in sorted(o.rglob("*")) if p.is_file() and p.name not in ("sw.js", "live.json"))).hexdigest()[:12]
    sw = o / "sw.js"; sw.write_text(sw.read_text(encoding="utf-8").replace("__EXAM__", k["id"]).replace("__VERSION__", hsh).replace("/*TESTS*/", "".join(f"'{x['file']}', " for x in tests)), encoding="utf-8")
    return o


def build_root(ks, out):
    for f in ("app.css", "icon.svg", "404.html", "tap.css", "tap.js"):
        shutil.copy2(WEB / f, out / f)
    shutil.copy2(WEB / "_headers", out / "_headers")
    shutil.copy2(TOKENS, out / "tokens.css")
    (out / "fonts").mkdir(exist_ok=True)
    for f in (WEB / "fonts").iterdir():
        shutil.copy2(f, out / "fonts" / f.name)
    links = "\n".join(f'  <li><a href="{html.escape(k["id"])}/">{html.escape(k["short"])}</a></li>' for k in sorted(ks, key=lambda k: k["short"].lower()))
    (out / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Kalpa study trackers</title>
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="app.css">
<link rel="stylesheet" href="tap.css">
<script src="tap.js" defer></script>
</head>
<body class="nf">
<main class="nf-in">
  <img src="icon.svg" alt="" width="64" height="64">
  <p class="pick-brand">Kalpa study tracker · free</p>
  <h1>Choose your exam</h1>
  <p class="pick-sub">Today's topics, revisions and a countdown to your exam. No sign-up, works without internet, and your progress stays on your phone.</p>
  <ul class="pick">
{links}
  </ul>
  <p class="pick-foot">Need help? <a href="mailto:hustlerlobo29@gmail.com">hustlerlobo29@gmail.com</a><br>Kalpa Labs, Hyderabad · Not an official app of any exam body.</p>
</main>
</body>
</html>
""", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the offline phone tracker (PWA) for every exam kit.")
    ap.add_argument("--only", action="append", help="exam id; repeat for more")
    ap.add_argument("--out", default=str(DIST))
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ks = [k for k in exams() if not a.only or k["id"] in a.only]
    if a.only and len(ks) != len(set(a.only)):
        print("unknown exam id in --only", file=sys.stderr); return 2
    for k in ks:
        build_one(k, out)
        print(f"OK {k['id']}: {len(k['topics'])} topics, {len(k['subjects'])} subjects, {len(k['dates'])} official dates")
    build_root(ks, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
