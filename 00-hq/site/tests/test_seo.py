"""SEO checks (00-hq/design/SEO-CHECKS.md) for any static Kalpa site folder.

  python3 00-hq/site/tests/test_seo.py                       # 00-hq/site, https://kalpalabs.dpdns.org
  python3 00-hq/site/tests/test_seo.py <folder> <base-url> [--live] [--private=kits/thanks/index.html,...]

Checks every public .html page in the folder and its subfolders (Astro dist/x/index.html too). 404.html, any
--private page and any page carrying the draft banner must be noindex and stay out of the sitemap (sitemap.xml, or Astro's sitemap-index.xml).
--live also requests each external link once (checks 12). Exit 1 on any FAIL.
"""
import json, re, sys, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

import seo_extra   # rows 22-25 (23 Dec 2026 reel), in its own file

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://kalpalabs.dpdns.org"
PRIVATE = {"404.html", "tab-lifeboat/thanks/index.html",   # v2.6: the Tab Lifeboat thank-you page carries a purchase id; never indexed
           "map-story/download/index.html", "map-story/order/index.html",   # b8 Map Story: after-payment pages, noindex
           "agent-team/download/index.html",   # b8 Agent Team Template: after-payment download page, noindex (24 Dec 2026)
           "tab-lifeboat/s/index.html", "tab-lifeboat/invite/index.html",   # 2.7: a friend's shared tabs / invite code live in the #; never indexed
           "review/index.html"}   # verified buyer review form: reached only from a buyer's own email link, noindex
PRIVATE.add("map-story/trip/index.html")   # trip video maker: noindex and unlinked until its world map data is hosted and Akhil says yes (31 Dec 2026)
PRIVATE.add("chart-story/404.html")   # Chart Story app's own not-found page (24 Dec 2026), noindex
PRIVATE.add("tab-lifeboat/uninstall.html")   # "why did you leave?" page after an uninstall, noindex (moved off GitHub Pages 22 Dec 2026)
PRIVATE.add("apps/open/index.html")   # opens a paid app on another device from a private link in the #; noindex (31 Dec 2026)
PRIVATE.add("dynamic.html")   # b8 Kalpa QR Pro owner dashboard: behind an account key, noindex (23 Dec 2026)

# Paths the deploy adds at staging time, not in this folder: 00-hq/launch/stage_site.sh builds the free study tracker from
# 03-kits/tracker-app into /kits/app/ (24 Dec 2026: the shop home links it). --elsewhere=<prefix,...> adds more (the kit shop's
# own test checks its dist at the domain root, where the tracker is /app/ and the pay pages /pay/<kit>/ are Netlify functions).
ELSEWHERE = {"/kits/app/"}


_ROUTES = {}


def function_route(folder, href):
    """True when a Netlify function answers this path (config path in netlify/functions/*.mjs, e.g. /apps/pay/:item)."""
    if folder not in _ROUTES:
        pats = []
        for f in (folder / "netlify" / "functions").glob("*.mjs"):
            for m in re.finditer(r'config\s*=\s*\{[^}]*?path:\s*(\[[^\]]*\]|"[^"]+")', f.read_text(encoding="utf-8")):
                for route in re.findall(r'"([^"]+)"', m.group(1)):
                    pats.append(re.compile("^" + re.sub(r":[A-Za-z_]+", "[^/]+", re.escape(route).replace("\\:", ":")) + "$"))
        _ROUTES[folder] = pats
    path = href.split("#")[0].split("?")[0]
    return any(p.match(path) for p in _ROUTES[folder])


DRAFT_MARK = '<p class="draft" role="note">'


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self._in_title, self.meta, self.links, self.heads = "", False, {}, [], []
        self.imgs, self.ids, self.hrefs, self.srcs, self.ldjson, self._ld = [], set(), [], [], [], None
        self.canonical, self.icons = [], []   # icons: hrefs of <link rel="icon"> (row 21)
        self.svgs, self._svg_depth = [], 0  # outermost inline <svg> attributes (row 9: decorative ones are hidden from screen readers)

    def handle_starttag(self, tag, a):
        a = {k: (v or "") for k, v in a}
        if tag == "svg":
            if not self._svg_depth:
                self.svgs.append(a)
            self._svg_depth += 1
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "title" and not self.title:  # only the page title, not an <svg><title>
            self._in_title = True
        elif tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            if k:
                self.meta[k] = a.get("content", "")
        elif tag == "link":
            if a.get("rel", "").lower() == "canonical":
                self.canonical.append(a.get("href", ""))
            if "icon" in a.get("rel", "").lower().split():
                self.icons.append(a.get("href", ""))
            if a.get("href"):
                self.srcs.append(a["href"])
        elif re.fullmatch(r"h[1-6]", tag):
            self.heads.append(int(tag[1]))
        elif tag == "img":
            self.imgs.append(a)
            self.srcs.append(a.get("src", ""))
        elif tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
        elif tag == "script":
            if a.get("src"):
                self.srcs.append(a["src"])
            if a.get("type") == "application/ld+json":
                self._ld = ""

    def handle_endtag(self, tag):
        if tag == "svg" and self._svg_depth:
            self._svg_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._ld is not None:
            self.ldjson.append(self._ld)
            self._ld = None

    def handle_data(self, d):
        if self._in_title:
            self.title += d
        if self._ld is not None:
            self._ld += d


def parse(path):
    p = Page()
    p.feed(path.read_text(encoding="utf-8"))
    p.raw = path.read_text(encoding="utf-8")
    return p


def page_url(base, name):
    """index.html -> base/, emi/index.html -> base/emi/ (Astro directory format), about.html -> base/about."""
    if name == "index.html":
        return base + "/"
    if name.endswith("/index.html"):
        return base + "/" + name.removesuffix("index.html")
    return base + "/" + name.removesuffix(".html")


def sitemap_locs(folder, base):
    """(file name, locs) from sitemap.xml, or from sitemap-index.xml and its child sitemaps (Astro)."""
    for fname in ("sitemap.xml", "sitemap-index.xml"):
        sm = folder / fname
        if sm.exists():
            locs = [e.text for e in ET.parse(sm).iter() if e.tag.endswith("loc")]
            if fname == "sitemap-index.xml":
                kids = [folder / l[len(base):].lstrip("/") for l in locs if l.startswith(base)]
                locs = [e.text for k in kids if k.exists() for e in ET.parse(k).iter() if e.tag.endswith("loc")]
            return fname, locs
    return None, []


def check_page(name, p, base, folder):
    out = []
    fail = lambda n, msg: out.append(f"FAIL [{n}] {name}: {msg}")
    robots = p.meta.get("robots", "").lower()
    if name in PRIVATE:
        if "noindex" not in robots:
            fail(3, "private page must be noindex")
        return out
    if "noindex" in robots:
        fail(3, "public page has noindex")
    url = page_url(base, name)
    if len(p.canonical) != 1 or not p.canonical[0].startswith("https://"):
        fail(4, f"needs exactly one https canonical (found {p.canonical})")
    elif p.canonical[0].rstrip("/") != url.rstrip("/"):
        fail(4, f"canonical {p.canonical[0]} should be {url}")
    t = p.title.strip()
    if not 30 <= len(t) <= 60:
        fail(5, f"title is {len(t)} chars (30-60): {t!r}")
    d = p.meta.get("description", "")
    if not 70 <= len(d) <= 160:
        fail(6, f"description is {len(d)} chars (70-160)")
    if p.heads.count(1) != 1:
        fail(7, f"{p.heads.count(1)} <h1> tags")
    for a, b in zip(p.heads, p.heads[1:]):
        if b > a + 1:
            fail(8, f"heading jumps h{a} -> h{b}")
            break
    for img in p.imgs:
        if "alt" not in img:
            fail(9, f"<img src={img.get('src')!r}> has no alt")
        if not (img.get("width") and img.get("height")):
            fail(13, f"<img src={img.get('src')!r}> needs width and height")
    for svg in p.svgs:  # 17 Dec 2026 audit: an inline icon is either hidden (decorative) or named (meaningful)
        if svg.get("aria-hidden") != "true" and not (svg.get("aria-label") or svg.get("aria-labelledby")):
            fail(9, f"inline <svg{' id=' + repr(svg['id']) if svg.get('id') else ''}> needs aria-hidden=\"true\" (decorative) or aria-label / aria-labelledby")
    if not p.ldjson:
        fail(10, "no JSON-LD schema")
    types = set()
    for block in p.ldjson:
        try:
            data = json.loads(block)
        except ValueError as e:
            fail(10, f"JSON-LD does not parse: {e}")
            continue
        items = data.get("@graph", [data]) if isinstance(data, dict) else data
        types |= {i.get("@type") for i in items if isinstance(i, dict)}
    org_types = {"Organization", "LocalBusiness", "BeautySalon", "HealthAndBeautyBusiness", "ExerciseGym", "SportsActivityLocation",
                 "RealEstateAgent", "EducationalOrganization", "Store", "ProfessionalService"}
    if name == "index.html" and p.ldjson and not ("WebSite" in types and types & org_types):
        fail(10, f"home needs Organization + WebSite schema (found {sorted(t for t in types if t)})")
    for h in p.hrefs:
        if h.startswith("#") and len(h) > 1 and h[1:] not in p.ids:
            fail(11, f"anchor {h} has no target")
        elif h.startswith("/") and not h.startswith("//"):
            target = folder / h.lstrip("/").split("#")[0].split("?")[0]
            if h != "/" and not (target.exists() or target.with_suffix(".html").exists() or function_route(folder, h)
                                 or any(h.startswith(x) for x in ELSEWHERE)):
                fail(11, f"internal link {h} has no file")
    for s in p.srcs + p.hrefs:
        if s.startswith("http://"):
            fail(16, f"insecure link {s}")
    for k in ("og:title", "og:description", "og:url", "og:image", "twitter:card"):
        if not p.meta.get(k):
            fail(18, f"missing {k}")
    og = p.meta.get("og:image", "")
    if og.startswith(base):
        f = folder / og[len(base):].lstrip("/")
        if not f.exists():
            fail(18, f"og:image file {f.name} missing")
        elif f.stat().st_size > 300_000:
            fail(18, f"og:image is {f.stat().st_size // 1000} KB (max 300)")
    if not p.icons:   # row 21 (reel "10 things before you hand over the site", 19 Dec 2026): the tab and phone home-screen icon
        fail(21, 'no <link rel="icon">')
    for h in p.icons:
        local = (h[len(base):] if h.startswith(base + "/") else h).split("?")[0].split("#")[0]
        if local.startswith("/") and not local.startswith("//"):
            f = folder / local.lstrip("/")
        elif local and ":" not in local and not local.startswith("//"):   # relative to the page (data: and other hosts skipped)
            f = (folder / name).parent / local
        else:
            continue
        if not f.exists():
            fail(21, f"icon {h} has no file")
    if "width=device-width" not in p.meta.get("viewport", ""):
        fail(15, "no mobile viewport meta")
    if len(p.raw.encode()) > 300_000:
        fail(14, f"HTML is {len(p.raw.encode()) // 1000} KB (max 300)")
    return out


def check_site(folder, base, live=False, private=()):
    folder, out = Path(folder), []
    PRIVATE.update(private)
    pages = sorted(f for f in folder.rglob("*.html") if "node_modules" not in f.parts and "tests" not in f.parts)
    if not pages:
        return [f"FAIL [0] no .html pages in {folder}"]
    names = {f: f.relative_to(folder).as_posix() for f in pages}
    # A page with the draft banner (legal pages before Akhil and a lawyer sign off) is private until the banner goes.
    PRIVATE.update(n for f, n in names.items() if DRAFT_MARK in f.read_text(encoding="utf-8"))
    public = [n for n in names.values() if n not in PRIVATE]
    robots = folder / "robots.txt"
    if not robots.exists():
        out.append("FAIL [2] robots.txt missing")
    else:
        r = robots.read_text()
        smname = sitemap_locs(folder, base)[0] or "sitemap.xml"
        if f"Sitemap: {base}/{smname}" not in r:
            out.append("FAIL [2] robots.txt must name the sitemap")
        if re.search(r"^Disallow:\s*/\s*$", r, re.M):
            out.append("FAIL [2] robots.txt blocks the whole site")
    smname, locs = sitemap_locs(folder, base)
    if not smname:
        out.append("FAIL [1] sitemap.xml missing")
    else:
        want = {page_url(base, n).rstrip("/") for n in public}
        if {l.rstrip("/") for l in locs} != want:
            out.append(f"FAIL [1] sitemap lists {sorted(locs)}, expected {sorted(want)}")
        if not all(l.startswith("https://") for l in locs):
            out.append("FAIL [1] sitemap URLs must be https")
    llms = folder / "llms.txt"
    if not llms.exists() or not llms.read_text().startswith("# "):
        out.append("FAIL [20] llms.txt missing or has no '# Title' first line")
    for f in pages:
        out += check_page(names[f], parse(f), base, folder)
    out += seo_extra.check(folder, {names[f]: parse(f) for f in pages if names[f] not in PRIVATE}, lambda h: function_route(folder, h))
    for img in list(folder.rglob("*.png")) + list(folder.rglob("*.jpg")) + list(folder.rglob("*.webp")):
        if img.stat().st_size > 300_000 and "test" not in img.parts:
            out.append(f"FAIL [13] {img.name} is {img.stat().st_size // 1000} KB")
    if live:
        seen = set()
        for f in pages:
            for h in parse(f).hrefs:
                if h.startswith("https://") and not h.startswith(base) and h not in seen:
                    seen.add(h)
                    try:
                        req = urllib.request.Request(h, method="HEAD", headers={"User-Agent": "KalpaSEOCheck/1.0"})
                        code = urllib.request.urlopen(req, timeout=15).status
                    except urllib.error.HTTPError as e:
                        code = e.code
                    except Exception:
                        code = 0
                    if code >= 400 and code not in (403, 405, 429) or code == 0:
                        out.append(f"FAIL [12] {h} answered {code}")
    return out


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    folder = Path(args[0]) if args else ROOT
    base = (args[1] if len(args) > 1 else BASE).rstrip("/")
    private = [x for a in argv if a.startswith("--private=") for x in a.split("=", 1)[1].split(",") if x]
    ELSEWHERE.update(x for a in argv if a.startswith("--elsewhere=") for x in a.split("=", 1)[1].split(",") if x.startswith("/"))
    problems = check_site(folder, base, "--live" in argv, private)
    for p in problems:
        print(p)
    print("PASS SEO checks" if not problems else f"{len(problems)} SEO problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
