#!/usr/bin/env python3
"""Security-header check for every Kalpa Labs website (engineering checklist: web security headers).

    python3 00-hq/site/test_headers.py          # stdlib only, no network, no build needed

Reads each site's netlify.toml / _headers (or <meta> CSP for pages that ship as files or on GitHub Pages) and asserts:
HSTS (1 year + subdomains), nosniff, strict-origin-when-cross-origin, a Permissions-Policy that grants only what the
page needs, clickjacking protection (frame-ancestors 'none' + X-Frame-Options DENY) except the BotBhai chat page that
client sites frame on purpose, and a CSP whose script-src never has 'unsafe-inline'/'unsafe-eval'. It also checks the
pages themselves: no inline <script> or on*= handlers where the CSP has no hash for them, and that hashes are current.
The same policies are loaded in Chromium with zero CSP violations by 00-hq/site/tests/csp_browser.py.
"""
import base64, hashlib, html.parser, importlib.util, pathlib, re, sys, tomllib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
HSTS = "max-age=31536000; includeSubDomains"

# site name -> (config file, folder whose HTML that config serves, mic allowed?)
NETLIFY = {
    "HQ site": ("00-hq/site/netlify.toml", "00-hq/site", False),
    "BotBhai": ("01-botbhai/botbhai/netlify.toml", "01-botbhai/botbhai/web", None),   # per-path, see test below
    "JobCard": ("02-jobcard/netlify.toml", "02-jobcard/web", True),
    "Jyotish": ("02-jobcard/apps/jyotish/netlify.toml", "02-jobcard/apps/jyotish", False),
    "Photo Studio": ("02-jobcard/apps/photo-studio/netlify.toml", "02-jobcard/apps/photo-studio", False),
    "Bhasha Kids": ("02-jobcard/apps/bhasha-kids/netlify.toml", "02-jobcard/apps/bhasha-kids", True),
}
HEADERS_FILES = {"Calculators (b5)": ("05-deals/site/public/_headers", "05-deals/site/dist", False)}
CAMERA_OK = {"Photo Studio", "/apps/photo/index.html", "/apps/photo/"}
BOTBHAI_FRAMED = {"/", "/index.html"}                      # chat page opened by widget.js on client sites
BOTBHAI_OWNER = ["inbox", "dashboard", "billing", "admin", "onboard"]   # owner screens: never framed


def netlify_rules(path):
    """[(for, {header-lower: value})] from a netlify.toml."""
    data = tomllib.loads((ROOT / path).read_text())
    return [(r["for"], {k.lower(): " ".join(str(v).split()) for k, v in r.get("values", {}).items()}) for r in data.get("headers", [])]


def headers_file_rules(text):
    """[(path, {header-lower: value})] from a Netlify / Cloudflare Pages _headers file."""
    rules, cur = [], None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"): continue
        if not line[0].isspace(): cur = (line.strip(), {}); rules.append(cur); continue
        k, _, v = line.strip().partition(":"); cur[1][k.strip().lower()] = v.strip()
    return rules


def headers_for(rules, path):
    """Headers Netlify sends for a path, refusing paths where two rules set the same header (Netlify may merge them)."""
    out = {}
    for pat, vals in rules:
        rx = "^" + re.escape(pat).replace(r"\*", ".*") + "$"
        if re.match(rx, path):
            for k, v in vals.items():
                if k == "content-security-policy" and k in out and out[k] != v:  # two CSPs = two policies, both enforced;
                    out[k] += ", " + v; continue                                  # one comma-joined header means the same (CSP3)
                if k == "permissions-policy" and k in out and out[k] != v:       # one comma-joined dictionary: the later key
                    out[k] += ", " + v; continue                                  # wins (RFC 8941 4.2.2), see permissions()
                if k == "referrer-policy" and k in out and out[k] != v:          # one comma-joined list: the last valid token
                    out[k] += ", " + v; continue                                  # wins (W3C Referrer Policy 8.1), see referrer()
                assert k not in out or out[k] == v, f"{path}: two rules set {k}; Netlify could merge them"
                out[k] = v
    return out


def permissions(value):
    """{feature: allowlist} of a Permissions-Policy header; a repeated feature keeps its last value (RFC 8941 dictionary)."""
    d = {}
    for part in value.split(","):
        k, _, v = part.strip().partition("=")
        if k: d[k.strip()] = v.strip()
    return d


REFERRER_TOKENS = {"no-referrer", "no-referrer-when-downgrade", "same-origin", "origin", "strict-origin", "origin-when-cross-origin",
                   "strict-origin-when-cross-origin", "unsafe-url"}


def referrer(value):
    """The policy a browser uses for a (possibly comma-joined) Referrer-Policy header: the last token it knows."""
    toks = [t.strip().lower() for t in (value or "").split(",") if t.strip().lower() in REFERRER_TOKENS]
    return toks[-1] if toks else None


def csp(value):
    """{directive: [sources]} of a CSP string."""
    d = {}
    for part in value.split(";"):
        bits = part.split()
        if bits: d[bits[0].lower()] = bits[1:]
    return d


def sha(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


class Page(html.parser.HTMLParser):
    """Inline scripts (run, not JSON data), inline styles, on*= handlers and target=_blank links without noopener."""
    def __init__(self, text):
        super().__init__(convert_charrefs=False); self.scripts, self.styles, self.handlers, self.blank, self.meta_csp = [], [], [], [], None
        self._in = None; self._buf = []; self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.handlers += [f"{tag} {k}" for k, _ in attrs if k.startswith("on")]
        if tag == "a" and a.get("target") == "_blank" and "noopener" not in (a.get("rel") or "") and "noreferrer" not in (a.get("rel") or ""): self.blank.append(a.get("href"))
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "content-security-policy": self.meta_csp = a.get("content")
        if tag == "script" and "src" not in a and (a.get("type") or "text/javascript") in ("text/javascript", "module", "application/javascript"): self._in = "script"; self._buf = []
        if tag == "style": self._in = "style"; self._buf = []
    def handle_data(self, data):
        if self._in: self._buf.append(data)
    def handle_entityref(self, name):
        if self._in: self._buf.append(f"&{name};")
    def handle_charref(self, name):
        if self._in: self._buf.append(f"&#{name};")
    def handle_endtag(self, tag):
        if self._in and tag == self._in:
            (self.scripts if tag == "script" else self.styles).append("".join(self._buf)); self._in = None


class Common:
    def assert_basics(self, name, h, mic, ref="strict-origin-when-cross-origin"):
        self.assertEqual(h.get("strict-transport-security"), HSTS, name)
        self.assertEqual(h.get("x-content-type-options"), "nosniff", name)
        self.assertEqual(referrer(h.get("referrer-policy")), ref, name)
        pp = permissions(h.get("permissions-policy", ""))
        # 25 Dec 2026: Photo Studio's live camera guide opens the camera on its own page only (camera=(self)); every
        # other site and app keeps it off.
        cam = name in CAMERA_OK
        self.assertEqual(pp.get("camera"), "(self)" if cam else "()", f"{name}: camera only for Photo Studio's live guide")
        self.assertEqual(pp.get("geolocation"), "()", name)
        self.assertEqual(pp.get("microphone"), "(self)" if mic else "()", name)

    def assert_csp(self, name, value, framed=False):
        c = csp(value)
        for d in ("default-src", "script-src", "object-src", "base-uri", "form-action") + (() if framed else ("frame-ancestors",)):
            self.assertIn(d, c, f"{name}: CSP has no {d}")
        for bad in ("'unsafe-inline'", "'unsafe-eval'", "*", "http:", "https:", "data:"):
            self.assertNotIn(bad, c["script-src"], f"{name}: script-src allows {bad}")
        self.assertEqual(c["object-src"], ["'none'"], name)
        self.assertIn(c["base-uri"], (["'none'"], ["'self'"]), name)
        if not framed: self.assertEqual(c["frame-ancestors"], ["'none'"], name)

    def assert_page(self, name, f, allowed_hashes=()):
        p = Page(f.read_text(errors="ignore"))
        self.assertEqual(p.handlers, [], f"{name} {f.name}: inline on*= handlers need 'unsafe-inline'; use addEventListener")
        for s in p.scripts:
            self.assertIn(sha(s), allowed_hashes, f"{name} {f.name}: inline <script> not allowed by the CSP; move it to a .js file")
        self.assertEqual(p.blank, [], f"{name} {f.name}: target=_blank without rel=noopener")
        return p


class NetlifySites(unittest.TestCase, Common):
    def test_simple_sites(self):
        for name, (cfg, folder, mic) in NETLIFY.items():
            if name == "BotBhai": continue
            with self.subTest(site=name):
                h = headers_for(netlify_rules(cfg), "/index.html")
                self.assert_basics(name, h, mic)
                self.assertEqual(h.get("x-frame-options"), "DENY", name)
                self.assert_csp(name, h["content-security-policy"])
                for f in sorted((ROOT / folder).glob("*.html")):
                    p = self.assert_page(name, f)
                    if p.meta_csp:  # page also carries a meta CSP for file:// use: the header must be at least as strict for scripts
                        self.assertNotIn("'unsafe-inline'", csp(p.meta_csp).get("script-src", []), f.name)

    def test_staged_apps_on_hq(self):
        # The four apps are served from the HQ site under /apps/ (00-hq/launch/stage_apps.sh drops their own netlify.toml):
        # only Bhasha Kids gets the microphone (Say it); the others and the site keep it off (audit 17 Dec 2026, fix 4).
        rules = netlify_rules("00-hq/site/netlify.toml")
        for path, mic in [("/apps/bhasha-kids/", True), ("/apps/bhasha-kids/index.html", True), ("/apps/photo/index.html", False),
                          ("/apps/jyotish/", False), ("/apps/qr/index.html", False), ("/index.html", False), ("/apps/pay/photo-in/", False)]:
            with self.subTest(path=path):
                h = headers_for(rules, path)
                self.assert_basics(path, h, mic)
                self.assertEqual(h.get("x-frame-options"), "DENY", path)
                self.assert_csp(path, h["content-security-policy"])

    def test_pinveil_on_hq(self):
        # PinVeil is served from the HQ site under /pinveil/ (stage_apps.sh). Its pages get a second CSP with no 'unsafe-inline'
        # anywhere and form-action 'none' (pen test 22 Dec 2026); dashboard and phone page are no-store and noindex.
        rules = netlify_rules("00-hq/site/netlify.toml")
        for path in ["/pinveil/", "/pinveil/index.html", "/pinveil/dashboard/", "/pinveil/phone.html", "/pinveil/docs/api.html"]:
            with self.subTest(path=path):
                h = headers_for(rules, path)
                self.assert_basics(path, h, False)
                self.assertEqual(h.get("x-frame-options"), "DENY", path)
                policies = h["content-security-policy"].split(", ")
                self.assertEqual(len(policies), 2, path)
                strict = csp(policies[1])
                self.assert_csp(path, policies[1])
                self.assertEqual(strict["style-src"], ["'self'"], path)
                self.assertEqual(strict["form-action"], ["'none'"], path)
                self.assertEqual(strict["connect-src"], ["'self'"], path)
        for path in ["/pinveil/dashboard/", "/pinveil/phone.html", "/pinveil/phone"]:
            h = headers_for(rules, path)
            self.assertEqual(h.get("cache-control"), "no-store", path)
            self.assertIn("noindex", h.get("x-robots-tag", ""), path)
        for f in sorted((ROOT / "08-microapps/pinveil").rglob("*.html")):
            if "node_modules" in f.parts or "test" in f.parts or "packages" in f.parts: continue
            self.assert_page("PinVeil " + str(f.relative_to(ROOT)), f)

    def test_tab_lifeboat_share_and_invite(self):
        # 2.7: the share and invite pages keep every site-wide header and CSP (script-src 'self'), send no referrer, aren't indexed.
        rules = netlify_rules("00-hq/site/netlify.toml")
        for path in ["/tab-lifeboat/s/", "/tab-lifeboat/s/index.html", "/tab-lifeboat/s/share.js", "/tab-lifeboat/invite/", "/tab-lifeboat/invite/invite.js"]:
            with self.subTest(path=path):
                h = headers_for(rules, path)
                self.assert_basics(path, h, False, ref="no-referrer")
                self.assertEqual(h.get("x-frame-options"), "DENY", path)
                self.assertIn("noindex", h.get("x-robots-tag", ""), path)
                self.assert_csp(path, h["content-security-policy"])
                self.assertEqual(csp(h["content-security-policy"])["script-src"], ["'self'"], path)
        self.assertIsNone(headers_for(rules, "/tab-lifeboat/thanks/").get("x-robots-tag"))   # the rule stays scoped to the two folders
        for f in ["00-hq/site/tab-lifeboat/s/index.html", "00-hq/site/tab-lifeboat/invite/index.html"]:
            with self.subTest(page=f):
                p = self.assert_page(f, ROOT / f)
                self.assertEqual(p.scripts, [], f)
        sitemap = (ROOT / "00-hq/site/sitemap.xml").read_text()
        self.assertNotIn("/tab-lifeboat/s/", sitemap); self.assertNotIn("/tab-lifeboat/invite/", sitemap)   # the public switch-... pages also start with /s

    def test_hq_style_unsafe_inline_is_documented(self):
        # style-src 'unsafe-inline' only where the page/script writes style="" attributes; the toml must say why
        for name, (cfg, _, _) in NETLIFY.items():
            text = (ROOT / cfg).read_text()
            if "'unsafe-inline'" in text:
                self.assertTrue(re.search(r"#[^\n]*'unsafe-inline'", text) and re.search(r'#[^\n]*style=""', text), f"{name}: say why style needs it")

    def test_botbhai(self):
        # main's layout (A266): one site-wide CSP that may be framed (widget.js embeds the chat page on client sites), and owner
        # pages add X-Frame-Options DENY + a second CSP "frame-ancestors 'none'". Netlify sends both; browsers enforce both.
        cfg, folder, _ = NETLIFY["BotBhai"]; rules = netlify_rules(cfg)
        site = dict(next(v for pat, v in rules if pat == "/*"))
        self.assert_basics("BotBhai", site, mic=True)
        self.assertNotIn("x-frame-options", site, "the chat page is framed by widget.js on client sites")
        self.assert_csp("BotBhai /*", site["content-security-policy"], framed=True)
        for page in BOTBHAI_OWNER:
            own = [v for pat, v in rules if pat == f"/{page}.html" and "content-security-policy" in v]
            self.assertEqual(len(own), 1, f"/{page}.html needs its own anti-framing rule")
            self.assertEqual(own[0].get("x-frame-options"), "DENY", page)
            self.assertEqual(csp(own[0]["content-security-policy"]).get("frame-ancestors"), ["'none'"], page)
        shipped = {p.stem for p in (ROOT / folder).glob("*.html")} - {"index.src", "404"}
        self.assertEqual(shipped - set(BOTBHAI_OWNER), set(), "a new BotBhai page needs its own anti-framing rule (or a reason it may be framed)")
        for f in (ROOT / folder).glob("*.html"):
            if f.name != "index.src.html": self.assert_page("BotBhai", f)  # index.src.html: build.py moves its scripts to app.js
        dist = ROOT / folder / "dist"
        for f in dist.glob("*.html"):  # present after build.py (test-all.sh builds it); site-wide CSP has no script hashes
            self.assert_page("BotBhai dist", f)


class HeadersFileSites(unittest.TestCase, Common):
    def test_calculators(self):
        for name, (path, dist, mic) in HEADERS_FILES.items():
            h = headers_for(headers_file_rules((ROOT / path).read_text()), "/index.html")
            self.assert_basics(name, h, mic)
            self.assertEqual(h.get("x-frame-options"), "DENY")
            self.assert_csp(name, h["content-security-policy"])
            text = (ROOT / path).read_text()
            if "'unsafe-inline'" in csp(h["content-security-policy"])["style-src"]:  # main (A266): Astro inlines component <style>
                self.assertTrue(re.search(r"#[^\n]*'unsafe-inline'", text), f"{name}: say why style needs it")
            for f in (ROOT / dist).rglob("*.html"):  # present after `npm run build`
                self.assert_page(name, f)

    def test_seo_client_sites(self):
        spec = importlib.util.spec_from_file_location("seo_bot", ROOT / "01-botbhai/botbhai/seo/seo_bot.py")
        seo = importlib.util.module_from_spec(spec); spec.loader.exec_module(seo)
        h = headers_for(headers_file_rules(seo.headers_file()), "/index.html")
        self.assert_basics("SEO site", h, mic=False)
        self.assertEqual(h.get("x-frame-options"), "DENY")
        c = csp(h["content-security-policy"]); self.assert_csp("SEO site", h["content-security-policy"])
        self.assertEqual(c["script-src"], ["'none'"])
        self.assertIn(sha(seo.CSS), c["style-src"], "the hash of the page's one <style> must be in style-src")
        self.assertNotIn("'unsafe-inline'", c["style-src"])


class FilePages(unittest.TestCase, Common):
    """Pages with no server headers: the meta CSP is all there is."""
    def test_exam_kit_phone_pages(self):
        pages = sorted((ROOT / "03-kits/engine/dist").glob("*/*-tracker.html"))
        self.assertTrue(pages)
        for f in pages:
            with self.subTest(page=f.name):
                p = Page(f.read_text())
                self.assertTrue(p.meta_csp, f"{f.name}: no meta CSP")
                c = csp(p.meta_csp)
                self.assertEqual(c["default-src"], ["'none'"])
                self.assertEqual(c["script-src"], [sha(s) for s in p.scripts], "script hash stale: rerun kit_engine.py")
                self.assertEqual(c["style-src"], [sha(s) for s in p.styles], "style hash stale: rerun kit_engine.py")
                self.assert_page("kit", f, [sha(s) for s in p.scripts])
                self.assertNotIn(' style="', f.read_text())

    def test_tab_lifeboat_site(self):
        # main (A266): each page carries its own meta CSP (its host sends no CSP header; A232 moves it to one that does)
        for f in sorted((ROOT / "04-extensions/site").glob("*.html")):
            with self.subTest(page=f.name):
                p = self.assert_page("Tab Lifeboat", f)
                self.assertTrue(p.meta_csp, f"{f.name}: no meta CSP")
                c = csp(p.meta_csp)
                self.assertIn(c.get("script-src"), (None, ["'self'"]), f.name)
                self.assertEqual(c.get("object-src"), ["'none'"], f.name)
                self.assertIn(c.get("base-uri"), (["'none'"], ["'self'"]), f.name)


class MetaFontRule(unittest.TestCase):
    """17 Dec 2026: the BotBhai add-on pages loaded Kalpa's fonts under a <meta> CSP of default-src 'none' with no
    font-src, so every phone showed system fonts. A page whose own CSP starts from 'none' must allow the fonts it loads."""

    def test_meta_csp_allows_its_fonts(self):
        bad = []
        for f in (ROOT / "00-hq/site").rglob("*.html"):
            if "node_modules" in f.parts:
                continue
            t = f.read_text(errors="ignore")
            m = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', t)
            if not m or "default-src 'none'" not in m.group(1):
                continue
            if re.search(r"\.woff2?\b", t) and "font-src" not in m.group(1):
                bad.append(str(f.relative_to(ROOT)))
        self.assertEqual(bad, [], "pages load fonts their CSP blocks")


class GoLinks(unittest.TestCase):
    """17 Dec 2026: /go/<code> short links for Telugu Deals posts may only ever forward to Cuelinks' clnk.in."""

    def test_go_rule_only_reaches_clnk_in(self):
        cfg = tomllib.loads((ROOT / "00-hq/site/netlify.toml").read_text())
        rules = [r for r in cfg.get("redirects", []) if r["from"].startswith("/go/")]
        self.assertEqual(len(rules), 1)
        self.assertTrue(rules[0]["to"].startswith("https://clnk.in/"), rules[0])
        self.assertEqual((rules[0]["from"], rules[0]["to"]), ("/go/:code", "https://clnk.in/:code"))  # one segment, no splat
        self.assertEqual(rules[0]["status"], 302)
        self.assertIn("Disallow: /go/", (ROOT / "00-hq/site/robots.txt").read_text())


class Parsers(unittest.TestCase):
    def test_overlap_is_refused(self):
        with self.assertRaises(AssertionError):
            headers_for([("/*", {"x-frame-options": "SAMEORIGIN"}), ("/x", {"x-frame-options": "DENY"})], "/x")
        # two CSPs stay two policies (BotBhai owner pages: site-wide + frame-ancestors 'none'), sent as one comma-joined header
        self.assertEqual(headers_for([("/*", {"content-security-policy": "a"}), ("/x", {"content-security-policy": "b"})], "/x"),
                         {"content-security-policy": "a, b"})
        # a later rule's microphone wins inside one comma-joined Permissions-Policy
        h = headers_for([("/*", {"permissions-policy": "camera=(), microphone=()"}), ("/x/*", {"permissions-policy": "camera=(), microphone=(self)"})], "/x/a")
        self.assertEqual(permissions(h["permissions-policy"]), {"camera": "()", "microphone": "(self)"})

    def test_inline_script_is_caught(self):
        p = Page('<script type="application/ld+json">{}</script><script>alert(1)</script><a target="_blank" href="x">x</a><b onclick="x()"></b>')
        self.assertEqual(p.scripts, ["alert(1)"]); self.assertEqual(p.blank, ["x"]); self.assertEqual(p.handlers, ["b onclick"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
