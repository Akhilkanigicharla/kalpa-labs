"""Tests for phone_tap.py with a fake phone (no emulator). Run: python3 00-hq/site/tests/test_phone_tap.py"""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import phone_tap as P

D = 440  # density: 1 dp = 2.75 px


def node(text="", cls="android.view.View", x=500, y=500, w=300, h=150, clickable=True, desc="", id=""):
    return {"text": text, "desc": desc, "id": id, "class": cls, "clickable": clickable, "x": x, "y": y, "w": w, "h": h}


WEB = node(cls="android.webkit.WebView", x=540, y=1200, w=1080, h=2000, clickable=False)  # top 200, bottom 2200


class Pure(unittest.TestCase):
    def test_density_makes_390dp(self):
        self.assertEqual(P.density_for(1080), 443)
        self.assertAlmostEqual(P.dp(1080, 443), 390, delta=1)

    def test_targets_inside_page_only_sorted(self):
        nodes = [WEB, node("Book", y=900), node("Top bar", y=100), node("Hi", y=400),
                 node("Half off", y=2190, h=100), node("Name", cls="android.widget.EditText", clickable=False, y=1500)]
        got = [t["label"] for t in P.targets(nodes, D)]
        self.assertEqual(got, ["Hi", "Book", "Name"])

    def test_clipped_at_edge_skipped(self):
        clipped = node("Send", y=2190, h=20)          # tree clips a half-hidden composer to 20 px at the bottom
        self.assertEqual(P.targets([WEB, clipped], D), [])

    def test_inline_labels_from_source(self):
        src = ('<p>Read <a href="/p">our privacy notice</a> now</p><p><a class="btn" href="#">Book</a></p>'
               '<li><small><a href="?demo=1">See a  demo</a></small></li><a href="/x">Alone</a>'
               '<p><a role="button" href="#">Go</a></p>')
        self.assertEqual(P.inline_labels(src), {"our privacy notice", "See a demo"})

    def test_no_webview_no_targets(self):
        self.assertEqual(P.targets([node("Book")], D), [])

    def test_inline_link_flag(self):
        link = node("privacy", x=600, y=800, w=150, h=50)
        text = node("Read our", x=400, y=800, w=250, h=50, clickable=False)   # right edge 525 = link left edge 525
        alone = node("Small", x=600, y=1300, w=150, h=50)
        ts = {t["label"]: t for t in P.targets([WEB, link, text, alone], D)}
        self.assertTrue(ts["privacy"]["inline"])
        self.assertFalse(ts["Small"]["inline"])
        self.assertEqual(ts["Small"]["h_dp"], 18.2)

    def test_judge_levels(self):
        recs = [{"page": "a", "theme": "light", "error": "", "taps": [
            {"label": "ok", "h_dp": 48, "inline": False, "changed": True, "error": ""},
            {"label": "tiny", "h_dp": 20, "inline": False, "changed": True, "error": ""},
            {"label": "inl", "h_dp": 20, "inline": True, "changed": True, "error": ""},
            {"label": "dead", "h_dp": 48, "inline": False, "changed": False, "error": ""},
            {"label": "boom", "h_dp": 48, "inline": False, "changed": False, "error": "RuntimeError: x"}]},
            {"page": "b", "theme": "dark", "error": "", "taps": []}]
        rows = P.judge(recs)
        self.assertEqual([(r[0], r[3][:10]) for r in rows],
                         [("FAIL", "'tiny' is "), ("WARN", "tap 'dead'"), ("FAIL", "tap 'boom'"), ("FAIL", "no tap tar")])


class FakePhone:
    """Two pages; 'Book' changes the screen, 'Dead' does nothing, 'Call' leaves Chrome. Scrolling once shows 'Footer'."""

    def __init__(self):
        self.page, self.scrolled, self.state, self.app, self.log = "", 0, "", P.CHROME, []
        self.prompt = True      # Chrome's notification prompt over the first page

    def shell(self, cmd):
        self.log.append(cmd)
        if cmd == "wm size":
            return "Physical size: 1080x2400"
        if cmd == "wm density":
            return "Physical density: 420\nOverride density: 443"
        if cmd.startswith("am start"):
            self.page, self.scrolled, self.state, self.app = cmd.split("'")[1], 0, "", P.CHROME
        return ""

    def ui(self):
        if self.prompt:
            return [node("Chrome notifications", clickable=False), node("No thanks", y=1300)]
        if "404" in self.page:
            raise RuntimeError("uiautomator dump failed")
        ns = [WEB, node("Welcome", clickable=False, y=300)]
        if self.scrolled == 0:
            ns += [node("Book", y=600), node("Dead", y=900), node("Call", y=1200)]
        else:
            ns += [node("Footer", y=1000), node("Book", y=1800)]
        if self.state:
            ns.append(node(self.state, clickable=False, y=1600))
        return ns

    def tap_node(self, n):
        self.log.append("tap " + n["text"])
        if n["text"] == "No thanks":
            self.prompt = False
        if n["text"] in ("Book", "Footer"):
            self.state = "Booked"
        if n["text"] == "Call":
            self.app = "com.android.dialer"

    def helpers(self):
        return {"shell": self.shell, "ui": self.ui, "tap_node": self.tap_node, "screenshot": lambda p: p,
                "scroll": lambda *a: setattr(self, "scrolled", self.scrolled + 1), "wait_stable": lambda: None,
                "current_app": lambda: self.app, "sleep": lambda s: None}


class Drive(unittest.TestCase):
    def test_drive_and_report(self):
        ph = FakePhone()
        with tempfile.TemporaryDirectory() as d:
            for theme in ("light", "dark"):
                P.drive(ph.helpers(), "http://localhost:8601/", ["index.html", "404.html"], d, theme, settle=0)
            light = json.loads((pathlib.Path(d) / "light.json").read_text())
            taps = {t["label"]: t for t in light[0]["taps"]}
            self.assertEqual(list(taps), ["Book", "Dead", "Call", "Footer"])   # Book once, though seen twice
            self.assertTrue(taps["Book"]["changed"] and taps["Call"]["changed"] and taps["Footer"]["changed"])
            self.assertFalse(taps["Dead"]["changed"])
            self.assertEqual(taps["Footer"]["scroll"], 1)
            self.assertIn("uiautomator", light[1]["error"])
            self.assertIn("wm density 443", ph.log)
            self.assertIn("cmd uimode night yes", ph.log)
            self.assertIn("tap No thanks", ph.log)
            self.assertEqual(P.report(d), 1)                                    # 404 page error = FAIL
            rep = (pathlib.Path(d) / "report.md").read_text()
            self.assertIn("tap 'Dead': nothing on screen changed", rep)
            self.assertIn("| index.html | dark | 4 |", rep)


    def test_empty_page_gets_one_more_look(self):
        ph = FakePhone(); ph.prompt = False
        real, calls = ph.ui, []
        def flaky():                    # the first read of the page is a half-built tree with no targets
            calls.append(1)
            return [WEB, node("Welcome", clickable=False, y=300)] if len(calls) <= 6 else real()
        h = ph.helpers(); h["ui"] = flaky
        with tempfile.TemporaryDirectory() as d:
            P.drive(h, "http://localhost:8601/", ["index.html"], d, "light", settle=0)
            light = json.loads((pathlib.Path(d) / "light.json").read_text())
            self.assertEqual(len(light), 1)                     # one record, not a FAIL row plus a retry row
            self.assertIn("Book", [t["label"] for t in light[0]["taps"]])
            self.assertGreater(len([c for c in ph.log if c.startswith("am start")]), 2)   # the page was opened again


if __name__ == "__main__":
    unittest.main(verbosity=1)
