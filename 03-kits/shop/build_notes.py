"""Free study-notes pages: /kits/notes/ and /kits/notes/<kit>/, built from the exam-kit memory notes (17 Dec 2026).

Why: Akhil, 17 Dec 2026: "if we build a greater products and don't able to reach audiance means no use". People search
for "<exam> syllabus notes in Telugu"; these pages answer that for free and point to the kit. Only notes of kits on sale,
which were fact-checked three ways on 12 Dec 2026 (03-kits/research/factcheck/ERRORS-2026-12-12.md), are published.
No prices, no dates and no claims beyond the notes themselves.

    python3 03-kits/shop/build_notes.py            # writes 03-kits/shop/dist/notes/ (run after build_shop.py)
"""
import html, importlib.util, json, pathlib, shutil

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("build_shop", HERE / "build_shop.py")
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
MEMORY = HERE.parent / "exam-kits" / "memory"
# kit page id -> (memory file, short name, Telugu name or "")
EXAMS = {"tgpsc-group2": ("tgpsc-group-2", "TGPSC Group 2", "టీజీపీఎస్సీ గ్రూప్ 2"),
         "tgpsc-group3": ("tgpsc-group-3", "TGPSC Group 3", "టీజీపీఎస్సీ గ్రూప్ 3"),
         "ssc-cgl": ("ssc-cgl", "SSC CGL", ""),
         "gate-2027-cs": ("gate-2027-cs", "GATE CS", "")}
_h = lambda s: html.escape(str(s), quote=True)
EXTRA_CSS = ".nt h3{margin:0 0 6px;font-size:17px}.nt p{margin:6px 0}"
CHANNEL = "https://t.me/kalpalabs"  # Kalpa Labs' own Telegram channel: two checked notes a day (marketing autopilot)
JOIN = (f'<div class="card"><p><b>Two new notes a day, free:</b> join the Kalpa Labs Telegram channel. No spam, leave any time.</p>'
        f'<span class="te" lang="te">రోజుకు రెండు కొత్త నోట్స్, ఉచితంగా: Kalpa Labs టెలిగ్రామ్ ఛానెల్‌లో చేరండి.</span>'
        f'<a class="btn alt" href="{CHANNEL}" rel="noopener" target="_blank">Join on Telegram</a></div>')


def _subjects(kit):
    """Syllabus line -> (subject, Telugu subject) from the exam's own file (the same file the kit and shop use)."""
    d = next(x for x in S.exams() if x["id"] == kit)
    return {t["en"]: (t["subject"], t["subject_te"]) for t in S.E.topics(d)}


def notes(kit):
    d = json.loads((MEMORY / f"{EXAMS[kit][0]}.json").read_text(encoding="utf-8"))
    return [n for n in d["notes"] if str(n.get("en", "")).strip()]


def exam_page(kit, base):
    _, short, te_name = EXAMS[kit]
    ns = notes(kit)
    te = any(n.get("te") for n in ns)
    card = lambda n: (f'<div class="card nt"><h3>{_h(n.get("topic") or n.get("line"))}</h3>'
                      + (f'<p class="te" lang="te">{_h(n["te"])}</p>' if n.get("te") else "")
                      + f'<p>{_h(n["en"])}</p></div>')
    # Audit 17 Dec 2026 (Laws of UX L8): up to 117 notes on one page with no way to jump. Notes are now grouped under the
    # syllabus subject they belong to (from the exam's own syllabus file), with a jump list at the top.
    groups = []
    for n in ns:
        sub = _subjects(kit).get(n.get("topic"), ("Other notes", ""))
        if not groups or groups[-1][0] != sub:
            groups.append((sub, []))
        groups[-1][1].append(n)
    jump = ('<nav class="card" aria-label="Subjects"><p><b>Jump to a subject</b></p><ul class="ticks">'
            + "".join(f'<li><a href="#s{i + 1}">{_h(en)}</a> ({len(g)})</li>' for i, ((en, _t), g) in enumerate(groups)) + "</ul></nav>")
    cards = "".join(f'<h2 id="s{i + 1}">{_h(en)}</h2>' + (f'<span class="te" lang="te">{_h(te_s)}</span>' if te_s else "")
                    + "".join(card(n) for n in g) for i, ((en, te_s), g) in enumerate(groups))
    kit_link = (f'<a class="btn" href="{S._pre(base)}/{_h(kit)}/">See the {_h(short)} exam kit</a>'
                if kit in S.CFG.get("official_checked", []) else "")
    body = f"""<header class="hero"><div class="wrap"><p class="crumb"><a href="{S._pre(base)}/notes/">All free notes</a></p>
<h1>{_h(short)} memory notes{' in Telugu and English' if te else ''}</h1>
{f'<span class="te" lang="te">{_h(te_name)} సిలబస్ గుర్తుంచుకునే చిట్కాలు</span>' if te_name else ''}
<p>One short way to remember each line of the official syllabus. Free to read and share.</p></div></header>
<div class="vine" aria-hidden="true"></div><main class="wrap">
<div class="card"><p><b>How to use these:</b> read one note, close the page, and say the idea back in your own words. Come back to the
same note after a day and again after a week.</p>{kit_link}</div>
{JOIN}<p><b>{len(ns)} notes, in syllabus order.</b></p>{jump}{cards}{JOIN}
<h2>How these were checked</h2><div class="card"><p>Every note was checked against the exam body's own syllabus and official
sources, then by expert sources, and checked again in a full audit in December 2026. Spot a mistake? Write to us and we
fix it. Check the official site for dates and changes.</p></div></main>"""
    title = f"{short} memory notes{' in Telugu & English' if te else ' for every syllabus topic'}: free"
    desc = (f"{len(ns)} free, checked memory notes for the {short} syllabus{', in Telugu and English' if te else ''}: "
            "one simple way to remember each topic.")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "LearningResource", "name": title, "description": desc, "inLanguage": ["en", "te"] if te else ["en"],
         "isAccessibleForFree": True, "educationalLevel": "Competitive exam", "learningResourceType": "Study notes",
         "provider": {"@type": "Organization", "name": "Kalpa Labs"}, "url": f"{base}/notes/{kit}/"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Free notes", "item": f"{base}/notes/"},
            {"@type": "ListItem", "position": 2, "name": short, "item": f"{base}/notes/{kit}/"}]}]}
    return title, desc, body, ld


def index_page(base):
    cards = "".join(f'<div class="card"><h3>{_h(short)}</h3><p class="note">{len(notes(k))} notes</p>'
                    f'<a class="btn alt" href="{S._pre(base)}/notes/{_h(k)}/">Read the {_h(short)} notes</a></div>'
                    for k, (_, short, _t) in EXAMS.items())
    body = f"""<header class="hero"><div class="wrap"><p class="crumb"><a href="{S._pre(base)}/">All Kalpa exam kits</a></p>
<h1>Free exam memory notes</h1><span class="te" lang="te">ఉచిత పరీక్ష నోట్స్: తెలుగు మరియు ఇంగ్లీష్</span>
<p>Checked notes for each line of the syllabus, in Telugu and English where the exam is in Telangana.</p></div></header>
<div class="vine" aria-hidden="true"></div><main class="wrap"><h2>Pick your exam</h2><div class="grid">{cards}</div>{JOIN}</main>"""
    return ("Free exam memory notes: TGPSC, SSC CGL, GATE CS",
            "Free, checked memory notes for TGPSC Group 2 and 3 (Telugu and English), SSC CGL and GATE CS: one simple way to remember each syllabus line.",
            body, {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": f"{base}/notes/{k}/", "name": v[1]} for i, (k, v) in enumerate(EXAMS.items())]})


def build(out=S.DIST, base=None):
    base = (base or S.CFG["base"]).rstrip("/")
    out = pathlib.Path(out)
    pages = {"notes/index.html": index_page(base)} | {f"notes/{k}/index.html": exam_page(k, base) for k in EXAMS}
    css0 = S.CSS
    S.CSS = css0 + EXTRA_CSS
    try:
        for path, (title, desc, body, ld) in pages.items():
            f = out / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(S.page(path, title, desc, body, ld, base), encoding="utf-8")
    finally:
        S.CSS = css0
    for f in ("tap.css", "tap.js"):
        shutil.copy(S.ROOT / "00-hq" / "design" / f, out / f)
    return out, list(pages)


if __name__ == "__main__":
    out, pages = build()
    print(f"{len(pages)} notes pages -> {out}/notes/")
