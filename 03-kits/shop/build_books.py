"""Recommended-books pages for the exam kits: /kits/books/ and /kits/books/<exam>/, built from books.json.

Amazon.in does not allow affiliate links inside documents, e-books or emails (Associates help topic "Offline Use of
Associates Links and Ads", read 10 Dec 2026), so the kit files carry only a plain link to these public pages, and only
these pages carry Amazon links. With an affiliate tag set, every link says "Ad" up front (ASCI influencer guidelines:
"upfront and prominent"), carries rel="sponsored", and the page states "As an Amazon Associate I earn from qualifying
purchases" before the list (Operating Agreement section 10). No redirects or cloaking: links go straight to amazon.in.

    python3 03-kits/shop/build_books.py            # writes 03-kits/shop/dist/books/ (run after build_shop.py)
"""
import html, importlib.util, json, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("build_shop", HERE / "build_shop.py")
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
CFG = json.loads((HERE / "books.json").read_text(encoding="utf-8"))
ASIN = re.compile(r"^[0-9A-Z]{10}$")
TAG = re.compile(r"^[a-z0-9-]{3,40}-21$")              # Amazon.in tracking ids end in -21
STATUSES = ("TO_VERIFY", "VERIFIED")
DISCLOSE = "Ad: the Amazon links on this page are affiliate links. As an Amazon Associate I earn from qualifying purchases. Your price stays the same."
_h = lambda s: html.escape(str(s), quote=True)
EXTRA_CSS = ".ad{display:inline-block;font:700 12px/1 var(--f-mono);padding:4px 6px;border-radius:var(--r-s);background:var(--warn);color:var(--bg);margin-right:6px}"


def validate(cfg=CFG):
    e = []
    tag = cfg.get("affiliate_tag", "")
    if tag and not TAG.match(tag): e.append("affiliate_tag must look like yourname-21 (Amazon.in tracking id)")
    for x, ex in cfg["exams"].items():
        if not re.fullmatch(r"[a-z0-9-]+", x): e.append(f"{x}: bad id")
        if len(ex.get("sources") or []) < 2: e.append(f"{x}: needs at least 2 expert sources")
        if not ex.get("books"): e.append(f"{x}: no books")
        for b in ex.get("books", []):
            w = f"{x} / {b.get('title')}"
            for k in ("title", "author", "publisher", "for", "why"):
                if not str(b.get(k, "")).strip(): e.append(f"{w}: missing {k}")
            if not ASIN.match(str(b.get("asin", ""))): e.append(f"{w}: asin must be 10 capital letters/digits")
            if b.get("status") not in STATUSES: e.append(f"{w}: status must be one of {STATUSES}")
            if cfg.get("live") and b.get("status") != "VERIFIED": e.append(f"{w}: open it on amazon.in and mark VERIFIED before live")
    return e


def url(b, tag):
    return f"https://www.amazon.in/dp/{b['asin']}" + (f"?tag={tag}" if tag else "")


def kit_link(kit_id, cfg=CFG):
    """Plain (untagged) link to our own books page for a paid kit, or None while the pages are not live."""
    if not cfg.get("live"): return None
    for x, ex in cfg["exams"].items():
        if kit_id in ex.get("kit_ids", []) or kit_id == x: return f"{cfg['base'].rstrip('/')}/books/{x}/"
    return None


def exam_page(x, ex, base, tag):
    ad = f'<span class="ad">Ad</span>' if tag else ""
    rel = "sponsored noopener" if tag else "noopener"
    cards = "".join(
        f'<div class="card"><h3>{_h(b["title"])}</h3><p class="note">{_h(b["author"])} · {_h(b["publisher"])}{(" · " + _h(b["edition"])) if b.get("edition") else ""}</p>'
        f'<p><b>For:</b> {_h(b["for"])}. {_h(b["why"])}</p>'
        f'<p>{ad}<a class="btn alt" href="{_h(url(b, tag))}" rel="{rel}" target="_blank">See it on Amazon.in</a></p></div>'
        for b in ex["books"])
    disclose = f'<p class="card"><span class="ad">Ad</span>{_h(DISCLOSE)}</p>' if tag else ""
    kit = (f'<a class="btn alt" href="{S._pre(base)}/{_h(x)}/">See the {_h(ex["short"])} exam kit</a>'
           if x in S.CFG.get("official_checked", []) else "")   # only kits on sale have a page to link to
    srcs = "".join(f"<li>{_h(s.split('/')[2])}</li>" for s in ex["sources"])
    body = f"""<header class="hero"><div class="wrap"><p class="crumb"><a href="{S._pre(base)}/books/">All book lists</a></p>
<h1>{_h(ex['short'])}: books worth buying</h1><p>Short list, with the part of the syllabus each book covers.</p></div></header>
<div class="vine" aria-hidden="true"></div><main class="wrap">{disclose}
<div class="card"><p><b>Free first.</b> {_h(ex['free_first'])}</p></div>
<h2>Books</h2>{cards}
<h2>How we picked</h2><div class="card"><p>Books named by at least two of these exam guides, checked {_h(CFG['checked'])}. Buy the latest edition and check it matches the current official syllabus.</p><ul>{srcs}</ul>
{kit}</div></main>"""
    title = f"{ex['short']} books: our short list of the ones worth buying"
    if len(title) > 60: title = f"{ex['short']} books: our short list"
    desc = f"The {len(ex['books'])} books most {ex['short']} guides recommend, with the syllabus part each one covers. Free resources first."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "ItemList", "name": title, "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": b["title"]} for i, b in enumerate(ex["books"])]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Book lists", "item": f"{base}/books/"},
            {"@type": "ListItem", "position": 2, "name": ex["short"], "item": f"{base}/books/{x}/"}]}]}
    return title, desc, body, ld


def index_page(base):
    cards = "".join(f'<div class="card"><h3>{_h(ex["short"])}</h3><p class="note">{len(ex["books"])} books</p>'
                    f'<a class="btn alt" href="{S._pre(base)}/books/{_h(x)}/">See the {_h(ex["short"])} books</a></div>' for x, ex in CFG["exams"].items())
    body = f"""<header class="hero"><div class="wrap"><p class="crumb"><a href="{S._pre(base)}/">All Kalpa exam kits</a></p><h1>Exam book lists</h1>
<p>The few books each exam really needs, and the free resources to use first.</p></div></header><div class="vine" aria-hidden="true"></div>
<main class="wrap"><h2>Pick your exam</h2><div class="grid">{cards}</div></main>"""
    return "Exam book lists: TGPSC, UPSC, SSC CGL, GATE", "Short, checked book lists for TGPSC Group 2 and 3, UPSC CSE 2027, SSC CGL and GATE 2027 CS, with free resources first.", body, {
        "@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{base}/books/{x}/", "name": ex["short"]} for i, x_ex in enumerate(CFG["exams"].items()) for x, ex in [x_ex]]}


def build(out=S.DIST, base=None):
    errs = validate()
    if errs: raise ValueError("; ".join(errs))
    base = (base or CFG["base"]).rstrip("/")
    tag = CFG.get("affiliate_tag", "")
    out = pathlib.Path(out)
    pages = {"books/index.html": index_page(base)} | {f"books/{x}/index.html": exam_page(x, ex, base, tag) for x, ex in CFG["exams"].items()}
    css0 = S.CSS
    S.CSS = css0 + EXTRA_CSS
    try:
        for path, (title, desc, body, ld) in pages.items():
            f = out / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(S.page(path, title, desc, body, ld, base), encoding="utf-8")
    finally:
        S.CSS = css0
    for f in ("tap.css", "tap.js"):                      # Kalpa tap feedback, the same copy build_shop.py ships
        shutil.copy(S.ROOT / "00-hq" / "design" / f, out / f)
    S.copy_icons(out)                                     # tab icons, linked relatively by S.page()
    S.copy_fonts(out)                                     # S.page() points at /fonts/: ship them when books build alone
    sm = out / "sitemap.xml"                              # build_shop.py wrote it: add the book pages once
    if sm.exists():
        t = sm.read_text(encoding="utf-8")
        add = "".join(f"<url><loc>{base}/{p.removesuffix('index.html')}</loc></url>" for p in pages if f"{base}/{p.removesuffix('index.html')}<" not in t)
        sm.write_text(t.replace("</urlset>", add + "</urlset>"), encoding="utf-8")
    return out, list(pages)


if __name__ == "__main__":
    o, ps = build(base=sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"built {len(ps)} book pages in {o}/books")
