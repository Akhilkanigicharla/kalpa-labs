"""Static checks for the Kalpa Labs home, 404 and privacy pages (17 Dec 2026 site audit fixes). No browser, stdlib only.
Run: python3 00-hq/site/tests/test_home_static.py
Each check names the audit row it guards (00-hq/design/UX-PATTERNS.md, DESIGN-POLISH.md, ENGINEERING-CHECKS.md)."""
import hashlib
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
HTML = (SITE / "index.html").read_text(encoding="utf-8")
BOTBHAI_HTML = (SITE / "botbhai" / "index.html").read_text(encoding="utf-8")
JS = (SITE / "app.js").read_text(encoding="utf-8")
NO_MOTION = "@media (prefers-reduced-motion:no-preference){"


def inside(css, i, opener):
    """True when position i sits inside a block that starts with `opener` (brace counting from the nearest opener)."""
    start = css.rfind(opener, 0, i)
    if start < 0:
        return False
    depth = 0
    for ch in css[start:i]:
        depth += ch == "{"
        depth -= ch == "}"
    return depth > 0


class Home(unittest.TestCase):
    def test_app_js_cache_bust_is_current(self):  # row 44: app.js is cached for a year, so ?v= must follow its contents
        want = hashlib.sha256((SITE / "app.js").read_bytes()).hexdigest()[:8]
        for page in ("index.html", "botbhai/index.html"):
            text = (SITE / page).read_text(encoding="utf-8")
            self.assertIn(f'src="/app.js?v={want}"', text, f"{page}: stale app.js?v=: run python3 00-hq/site/tests/test_assets.py --fix")

    def test_products_panel_is_in_the_html(self):  # UX 2 skeleton / no empty section before app.js
        panel = re.search(r'<div class="card pview" id="pview" role="tabpanel" aria-labelledby="ptab-botbhai"[^>]*>(.*?)</div></div>', HTML, re.S)
        self.assertTrue(panel, "the BotBhai panel must be server-rendered in #pview")
        self.assertIn("<h3>BotBhai</h3>", panel.group(1))
        tabs = re.findall(r'<button type="button" role="tab" id="ptab-(\w+)" aria-selected="(\w+)" aria-controls="pview"', HTML)
        self.assertEqual([t[0] for t in tabs], ["botbhai", "kits", "lifeboat", "more"])
        self.assertEqual([t[1] for t in tabs], ["true", "false", "false", "false"])

    def test_no_placeholder_art(self):  # pro pass 18 Dec 2026 rule 10: no grey fake chat bars or blank cards
        self.assertNotIn('class="art"', HTML)
        self.assertNotIn("ART[", JS)
        self.assertNotIn("#8a8fa8", HTML + JS)

    def test_one_primary_action_in_the_hero(self):  # pro pass rule 2 + 6: one filled button, the chat is a text link
        hero = HTML[HTML.index('<div class="hero-copy">'):HTML.index('<div class="treebox"')]
        self.assertEqual(len(re.findall(r'class="btn ', hero)), 1, "one button in the hero text (the tree's tip button only shows on a tap)")
        self.assertIn('<a class="link-more" href="#demo" data-i="cta_demo">', hero)

    def test_tabs_follow_the_aria_tab_pattern(self):  # row 75 accessibility, L18 at most 5 choices
        for needle in ("aria-controls','pview'", "aria-labelledby','ptab-'", "ArrowRight", "ArrowLeft", "b.tabIndex=on?0:-1"):
            self.assertIn(needle, JS)
        self.assertEqual(len(re.findall(r"\{id:'\w+',rest:1,", JS)), 4, "four products share the More tools tab")

    def test_product_count_is_honest(self):  # audit fix 6; 31 Dec 2026: the tree, its tips and the cards name the same products
        tree = re.search(r"const BR=\[.*?\]\];", JS, re.S)[0]
        fruits = re.findall(r",\d+,'(\w+)','([^']+)','--l\d'\]", tree)
        described = dict(re.findall(r"\{id:'(\w+)',(?:rest:1,)?c:'--l\d',name:'([^']+)'", JS))
        self.assertEqual(dict(fruits), described, "every fruit opens its own product")
        cards = re.findall(r'<article class="pc[ "].*?<h4>([^<]+)</h4>', (SITE / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(sorted(cards), sorted(described.values()))
        n = len(re.findall(r'<article class="pc[ "]', (SITE / "index.html").read_text(encoding="utf-8")))  # 25 Dec: count every product
        self.assertIn(">Our products, each for one job</h2>", HTML)
        self.assertIn(f'<b class="gold">{n}</b>', HTML)
        self.assertIn(f'data-i="ft0">{n} products', HTML)
        self.assertNotIn("Six products", HTML); self.assertNotIn("Seven products", HTML)

    def test_home_shows_only_usable_products(self):  # 31 Dec 2026 (Akhil: "Only put finally developed products on the site", then his pick "The 9 usable today"; it replaces his 24 Dec "every developed product")
        home = (SITE / "index.html").read_text(encoding="utf-8")
        cards = re.findall(r'<article class="pc[ "].*?<h4>([^<]+)</h4>', home)
        self.assertEqual(sorted(cards), ["Agent Team Template", "BotBhai", "BotBhai Add-ons", "Chart Story", "Free exam notes", "Map Story", "Study tracker", "Tab Lifeboat", "Telugu Deals"])
        self.assertNotIn("Coming soon", home); self.assertNotIn("Trading Lab", cards)  # Trading Lab is own use, never for sale
        self.assertIn(f'<b class="gold">{len(cards)}</b>', home); self.assertIn(f'data-i="ft0">{len(cards)} products', home)
        section = re.findall(r'id="all-products".*?</section>', home, re.S)[0]
        self.assertEqual([b for b in re.findall(r'<a class="btn[^>]*>', section) if "data-i=" not in b], [], "a button that stays English in Telugu")
        for k in re.findall(r'data-i="(\w+)"', section):
            self.assertIn(k + ":", JS, "Telugu missing for " + k)
        # 25 Dec (Akhil: show every product): what is on sale comes first, and nothing opening soon carries a buy button
        chat = (SITE / "netlify/functions/chat.mjs").read_text(encoding="utf-8")
        for name in cards:
            self.assertIn(name.lower().removesuffix(" add-ons"), chat.lower(), "the chat must know every product on the home page")
        self.assertLess(section.index("<h4>Map Story</h4>"), section.index("<h4>BotBhai</h4>"))
        for a in re.findall(r'<article class="pc[ "].*?</article>', section):
            if 'class="pst soon"' in a: self.assertNotRegex(a, r"(?i)\b(buy|pay now|order now|add to cart)\b|₹|\$")

    def test_product_copy_matches_the_shop_and_extension(self):  # audit fix 6
        self.assertNotIn("payment page soon", JS)
        self.assertNotIn("all 6 for ₹499", JS)  # 31 Dec 2026: the paid exam kits leave the home page until they are finished
        self.assertIn("more:'/kits/notes/'", JS)
        self.assertNotIn("Planned: import from OneTab", JS)
        self.assertIn("For gyms, salons and real estate agents", JS)

    def test_decorative_svgs_in_app_js_are_hidden(self):  # SEO 9 / row 75
        for svg in re.findall(r"<svg[^>]*>", JS.split("/* ---------- live AI chat")[0].split("/* ---------- products")[1]):
            self.assertIn('aria-hidden="true"', svg)

    def test_form_send_has_a_timeout(self):  # UX 20, row 18
        send = JS[JS.index("async function sendForm"):JS.index("form.addEventListener('submit'")]
        self.assertRegex(send, r"setTimeout\(\(\)=>ctl\.abort\(\),15000\)")
        self.assertIn("signal:ctl.signal", send)

    def test_language_follows_the_phone(self):  # L19 default effect
        self.assertRegex(JS, r"let lang=\(navigator\.languages")
        self.assertIn("localStorage.getItem('kl-lang')||lang", JS)

    def test_chat_time_is_the_visitors_own(self):  # row 67 time zones
        self.assertNotIn("Asia/Kolkata", JS)

    def test_reduced_motion(self):  # T6
        css = HTML[HTML.index("<style>"):HTML.index("</style>")]
        for needle in ("scroll-behavior:smooth", "animation:pop", "animation:blink"):
            hits = [m.start() for m in re.finditer(re.escape(needle), css)]
            self.assertTrue(hits, needle)
            for i in hits:
                self.assertTrue(inside(css, i, NO_MOTION), f"{needle} must sit inside {NO_MOTION}")
        self.assertIn("matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'", JS)

    def test_one_accent_per_screen(self):  # L3, L11, polish 9
        self.assertIn('class="btn btn-ghost btn-cta"', HTML)
        self.assertIn('<a class="btn btn-ghost" href="#signup" data-i="s_cta"', HTML)
        self.assertIn('class="btn btn-ghost" type="button" id="formretry"', HTML)
        self.assertIn("'<a class=\"btn btn-ghost more\"", JS)

    def test_polish_shadow_and_quote(self):  # polish 16 + 17
        self.assertNotIn("color-mix(in srgb,var(--shade) 13%,transparent)", HTML)
        self.assertIn(".founder h2{hanging-punctuation:first}", HTML)

    def test_monthly_plan_says_how_to_stop(self):  # payments C2
        self.assertIn('data-i="f_stop">Monthly plan. Stop any time with one email.</p>', HTML)
        self.assertIn("f_stop:'", JS)


class CreamPages(unittest.TestCase):
    TOKENS_DARK = {"#0F1912", "#16231A", "#ECE7D8", "#A8B39B", "#2A3A2D", "#8FCB8C", "#E8B64A", "#E2CFA6"}

    def test_404_and_privacy_match_the_white_home(self):  # polish 10 design system (white since 25 Dec 2026)
        for name in ("404.html", "privacy.html"):
            page = (SITE / name).read_text(encoding="utf-8")
            if name == "404.html":  # its styles live in /404.css (23 Dec 2026), so the /pinveil/* CSP can't strip them
                self.assertIn('<link rel="stylesheet" href="/404.css">', page)
                self.assertNotIn("<style", page)
                self.assertNotIn("style=", page)
                page += (SITE / "404.css").read_text(encoding="utf-8")
            self.assertRegex(page, r'<html lang="en" data-theme="light">', name)
            self.assertIn('<meta name="color-scheme" content="light">', page, name)
            self.assertIn('<meta name="theme-color" content="#FFFFFF">', page, name)
            self.assertNotIn("(prefers-color-scheme: dark)", page, name)
            for m in re.finditer(r"@media \(prefers-color-scheme:dark\)\{([^{]*)\{([^}]*)\}", page):
                self.assertIn(":not([data-theme=light])", m.group(1), f"{name}: a dark block must not override data-theme=light")
                self.assertLessEqual(set(re.findall(r"#[0-9A-Fa-f]{6}", m.group(2))), self.TOKENS_DARK, f"{name}: dark values come from tokens.css")


class BotBhaiPage(Home):
    """The same checks on /botbhai/, which carries its own copy of the page (2 Jan 2027: they used to run only there)."""
    @classmethod
    def setUpClass(cls):
        global HTML
        cls.home, HTML = HTML, BOTBHAI_HTML

    @classmethod
    def tearDownClass(cls):
        global HTML
        HTML = cls.home


if __name__ == "__main__":
    unittest.main(verbosity=1)
