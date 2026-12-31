"""Free study-notes pages: /kits/notes/ and /kits/notes/<kit>/, built from the exam-kit memory notes (17 Dec 2026).

Why: Akhil, 17 Dec 2026: "if we build a greater products and don't able to reach audiance means no use". People search
for "<exam> syllabus notes in Telugu"; these pages answer that for free and point to the kit. Only notes of kits on sale,
which were fact-checked three ways on 12 Dec 2026 (03-kits/research/factcheck/ERRORS-2026-12-12.md), are published, plus
the NOTES_ONLY exams, each with its own three-way check file (TG TET, 19 Dec 2026).
No prices, no dates and no claims beyond the notes themselves.

    python3 03-kits/shop/build_notes.py            # writes 03-kits/shop/dist/notes/ (run after build_shop.py)
"""
import functools, html, importlib.util, json, pathlib, shutil

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("build_shop", HERE / "build_shop.py")
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
MEMORY = HERE.parent / "exam-kits" / "memory"
# kit page id -> (memory file, short name, Telugu name or "")
EXAMS = {"tgpsc-group2": ("tgpsc-group-2", "TGPSC Group 2", "టీజీపీఎస్సీ గ్రూప్ 2"),
         "tgpsc-group3": ("tgpsc-group-3", "TGPSC Group 3", "టీజీపీఎస్సీ గ్రూప్ 3"),
         "ssc-cgl": ("ssc-cgl", "SSC CGL", ""),
         "gate-2027-cs": ("gate-2027-cs", "GATE CS", ""),
         "tg-tet-paper-1": ("tg-tet", "TG TET Paper 1", "టీజీ టెట్ పేపర్ 1"),
         "tg-tet-paper-2": ("tg-tet", "TG TET Paper 2 (Maths & Science)", "టీజీ టెట్ పేపర్ 2 (గణితం, సైన్స్)"),
         "tg-tet-paper-2-social": ("tg-tet", "TG TET Paper 2 (Social Studies)", "టీజీ టెట్ పేపర్ 2 (సాంఘిక శాస్త్రం)")}
# Free notes of exams that are not sold as a kit (Akhil, 19 Dec 2026: "Start TET notes"). Each passed its own three-way
# check (official/textbook, adversarial expert, fresh re-check of every fix); the per-note verdicts are in this file.
# One page per paper, and Paper II split by its Part IV option: 252 notes on one page was 376 KB and all of Paper II
# 290 KB, over the 250 KB page budget. Shared lines (Child Development, languages) show on every page that has them.
NOTES_ONLY = {k: "03-kits/research/factcheck/tg-tet-2026-12-19.json" for k in ("tg-tet-paper-1", "tg-tet-paper-2", "tg-tet-paper-2-social")}
TITLE = {"tg-tet-paper-2": "TG TET Paper 2 Maths & Science notes, Telugu: free",  # SEO cap 60 chars
         "tg-tet-paper-2-social": "TG TET Paper 2 Social Studies notes, Telugu: free"}
PAPER = {"tg-tet-paper-1": ("Paper I", None), "tg-tet-paper-2": ("Paper II", "option (b)"),
         "tg-tet-paper-2-social": ("Paper II", "option (a)")}  # (paper, sections left out)


def _in_page(kit, p, sec):
    paper, skip = PAPER[kit]
    return p["name"].split(" (")[0] == paper and not (skip and skip in sec["name"])
EXAM_FILES = HERE.parent / "exam-kits" / "exams"
_h = lambda s: html.escape(str(s), quote=True)
# Pro design pass 18 Dec 2026: notes read as an article (65ch measure, rules between notes, subject chips to jump),
# not as 117 boxes; the Telegram follow is the one filled button.
EXTRA_CSS = """
.nt{padding:20px 0;border-top:1px solid var(--rule);max-width:65ch}
.nt h3{margin:0 0 8px;font-size:var(--t-sm,14px);line-height:1.45;font-weight:600;color:var(--muted);text-wrap:pretty}.nt.more-of{border-top-style:dashed;padding-top:16px}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.nt p{margin:8px 0 0;line-height:1.6}.nt .te{font-size:var(--t-base,16px);line-height:1.7;color:var(--fg)}
.sec h2{margin-bottom:4px}
.sec .cnt{margin:0 0 8px;font:600 13px/1.4 var(--f-mono);color:var(--muted)}
.jump{list-style:none;margin:12px 0 0;padding:0;background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m)}
.jump li+li{border-top:1px solid var(--rule)}
.jump a{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px;padding:8px 16px;color:var(--fg);font-size:var(--t-sm,14px);font-weight:600;text-decoration:none}
.jump a span{flex:none;white-space:nowrap;font:600 13px/1 var(--f-mono);color:var(--muted)}
@media (hover:hover){.jump a:hover{background:var(--soft)}}
.jump a:focus-visible{outline-offset:-3px}
#jump-h{font-size:var(--t-2xl,24px);margin-top:40px}
.join .btn{margin-top:16px}
@media (max-width:420px){.jump,.list{margin-right:24px}}  /* row centres stay left of the 201 px Netlify badge */
.top{display:inline-flex;align-items:center;min-height:44px;font-size:var(--t-sm,14px);font-weight:600;text-decoration:none}
"""
CHANNEL = "https://t.me/kalpalabs"  # Kalpa Labs' own Telegram channel: two checked notes a day (marketing autopilot)
JOIN = (f'<section class="card join" aria-label="Telegram"><p><b>Two new notes a day, free:</b> join the Kalpa Labs Telegram channel. No spam, leave any time.</p>'
        f'<span class="te" lang="te">రోజుకు రెండు కొత్త నోట్స్, ఉచితంగా: Kalpa Labs టెలిగ్రామ్ ఛానెల్‌లో చేరండి.</span>'
        f'<a class="btn" href="{CHANNEL}" rel="noopener" target="_blank">Join on Telegram</a></section>')


@functools.lru_cache(maxsize=None)
def _subjects(kit):
    """Syllabus line -> (subject, Telugu subject) from the exam's own file (the same file the kit and shop use)."""
    if kit in NOTES_ONLY:  # not a shop kit: read the syllabus from the exam-kits file (papers > sections > topics)
        d = json.loads((EXAM_FILES / f"{EXAMS[kit][0]}.json").read_text(encoding="utf-8"))
        return {t: (sec["name"], "") for p in d["papers"] for sec in p["sections"] if _in_page(kit, p, sec)
                for t in sec["topics"]}
    d = next(x for x in S.exams() if x["id"] == kit)
    return {t["en"]: (t["subject"], t["subject_te"]) for t in S.E.topics(d)}


def notes(kit):
    d = json.loads((MEMORY / f"{EXAMS[kit][0]}.json").read_text(encoding="utf-8"))
    keep = _subjects(kit) if kit in PAPER else None  # a per-paper page shows only that paper's syllabus lines
    return [n for n in d["notes"] if str(n.get("en", "")).strip() and (keep is None or n.get("topic") in keep)]


def exam_page(kit, base):
    _, short, te_name = EXAMS[kit]
    ns = notes(kit)
    te = any(n.get("te") for n in ns)
    pre = S._pre(base)
    # a syllabus line may carry " — " (TG TET Science); the house style has no em dashes in prose (vibecheck)
    # UI pass 23 Dec 2026: a syllabus line with several notes shows its title once; the next notes on the same line
    # keep the title for screen readers only, so the page reads as one heading and its notes, not the heading again and again
    def card(n, prev=None):
        title = _h(str(n.get("topic") or n.get("line")).replace(" — ", ": "))
        same = prev is not None and (prev.get("topic") or prev.get("line")) == (n.get("topic") or n.get("line"))
        return (f'<article class="nt{" more-of" if same else ""}"><h3{" class=\"sr\"" if same else ""}>{title}</h3>'
                + (f'<p class="te" lang="te">{_h(n["te"])}</p>' if n.get("te") else "")
                + f'<p>{_h(n["en"])}</p></article>')
    # Audit 17 Dec 2026 (Laws of UX L8): up to 117 notes on one page with no way to jump. Notes are now grouped under the
    # syllabus subject they belong to (from the exam's own syllabus file), with a jump list at the top.
    by_sub = {}
    for n in ns:  # first-seen subject order; a subject's notes stay together even if written in two rounds
        by_sub.setdefault(_subjects(kit).get(n.get("topic"), ("Other notes", "")), []).append(n)
    groups = list(by_sub.items())
    if kit in PAPER:  # syllabus order, not the order the notes were written in
        d = json.loads((EXAM_FILES / f"{EXAMS[kit][0]}.json").read_text(encoding="utf-8"))
        order = [(sec["name"], "") for p in d["papers"] for sec in p["sections"] if _in_page(kit, p, sec)]
        groups.sort(key=lambda g: order.index(g[0]) if g[0] in order else len(order))
    jump = ('<nav aria-labelledby="jump-h" id="subjects"><h2 id="jump-h">Jump to a subject</h2><ul class="jump">'
            + "".join(f'<li><a href="#s{i + 1}">{_h(en)}<span>{len(g)}</span></a></li>' for i, ((en, _t), g) in enumerate(groups)) + "</ul></nav>")
    cards = "".join(f'<section class="sec" aria-labelledby="s{i + 1}"><h2 id="s{i + 1}">{_h(en)}</h2>'
                    + (f'<span class="te" lang="te">{_h(te_s)}</span>' if te_s else "") + f'<p class="cnt">{len(g)} notes</p>'
                    + "".join(card(n, g[k - 1] if k else None) for k, n in enumerate(g)) + f'<a class="top" href="#subjects">Back to subjects</a></section>'
                    for i, ((en, te_s), g) in enumerate(groups))
    kit_link = (f'<a class="more" href="{pre}/{_h(kit)}/">See the {_h(short)} exam kit{S.CHEV}</a>'
                if kit in S.CFG.get("official_checked", []) else "")
    body = f"""{S.topbar(base, "kits")}<main class="wrap">{S.crumb(f"{pre}/notes/", "All free notes")}
<h1>{_h(short)} memory notes</h1>
<p class="sub">{len(ns)} notes in syllabus order{', in Telugu and English' if te else ''}</p>
{f'<span class="te" lang="te">{_h(te_name)} సిలబస్ గుర్తుంచుకునే చిట్కాలు</span>' if te_name else ''}
<p class="lead">One short way to remember each line of the official syllabus. Free to read and share.</p>
<p class="prose"><b>How to use these:</b> read one note, close the page, and say the idea back in your own words. Come back to the
same note after a day and again after a week.</p>
{kit_link}
{jump}{JOIN}{cards}
<h2>How these were checked</h2><p class="prose">Every note was checked against the exam body's own syllabus and official
sources, then by expert sources, and checked again in a full audit in December 2026. Spot a mistake? Write to us and we
fix it. Check the official site for dates and changes.</p>{JOIN}</main>"""
    title = TITLE.get(kit) or f"{short} memory notes{' in Telugu & English' if te else ' for every syllabus topic'}: free"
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
    pre = S._pre(base)
    rows = "".join(S.row(f"{pre}/notes/{_h(k)}/", _h(short), f"{len(notes(k))} notes" + (" · Telugu + English" if te_n else ""))
                   for k, (_, short, te_n) in EXAMS.items())
    body = f"""{S.topbar(base, "kits")}<main class="wrap">{S.crumb(f"{pre}/", "All exam kits")}
<h1>Free exam memory notes</h1><span class="te" lang="te">ఉచిత పరీక్ష నోట్స్: తెలుగు మరియు ఇంగ్లీష్</span>
<p class="lead">Checked notes for each line of the syllabus, in Telugu and English where the exam is in Telangana.</p>
<h2>Pick your exam</h2><ul class="list">{rows}</ul>{JOIN}</main>"""
    return ("Free exam memory notes: TGPSC, TG TET, SSC CGL, GATE CS",
            "Free, checked memory notes for TGPSC Group 2 and 3 and TG TET (Telugu and English), SSC CGL and GATE CS: one simple way to remember each syllabus line.",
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
    S.copy_icons(out)
    return out, list(pages)


if __name__ == "__main__":
    out, pages = build()
    print(f"{len(pages)} notes pages -> {out}/notes/")
