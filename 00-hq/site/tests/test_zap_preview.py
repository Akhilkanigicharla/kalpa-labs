#!/usr/bin/env python3
"""Tests for zap_preview.py (A313): headers served, ZAP report judged, md block replaced not duplicated.

    python3 00-hq/site/tests/test_zap_preview.py
"""
import importlib.util, json, pathlib, sys, tempfile, unittest, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("zap_preview", HERE / "zap_preview.py")
Z = importlib.util.module_from_spec(spec); spec.loader.exec_module(Z)


def zap(alerts, version="2.16.1"):
    return {"@version": version, "site": [{"@name": "http://127.0.0.1:8601", "alerts": alerts}]}


HIGH = {"pluginid": "40012", "alert": "Cross Site Scripting (Reflected)", "riskcode": "3", "count": "2"}
MED = {"pluginid": "10038", "alert": "CSP: Wildcard | Directive\n`x`", "riskcode": "2", "instances": [{}, {}, {}]}
LOW = {"pluginid": "10036", "alert": "Server Leaks Version", "riskcode": "1", "count": "5"}


class Report(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.mds = []
        targets = []
        for t in Z.TARGETS:
            md = self.tmp / f"{t[0]}.md"
            md.write_text("# Load + pen test\n\n## Load test\nok\n\n## OWASP ZAP baseline scan\n\nNot run yet.\n")
            self.mds.append(md)
            targets.append(t[:5] + (str(md),))
        self._old, Z.TARGETS = Z.TARGETS, targets

    def tearDown(self):
        Z.TARGETS = self._old

    def put(self, tid, data):
        (self.tmp / f"{tid}.json").write_text(json.dumps(data))

    def test_high_fails_and_sorted(self):
        self.put("botbhai", zap([LOW, HIGH, MED]))
        self.put("jobcard", zap([LOW]))
        self.assertEqual(Z.report(self.tmp, "2026-12-06"), 1)
        text = self.mds[0].read_text()
        self.assertIn("High 1 · Medium 1 · Low 1", text)
        self.assertLess(text.index("Cross Site"), text.index("Server Leaks"))
        self.assertNotIn("Not run yet", text)
        self.assertIn("| Medium | CSP: Wildcard   Directive  x  | 10038 | 3 | NEW: triage |", text)
        self.assertIn("| High | Cross Site Scripting (Reflected) | 40012 | 2 | NEW: triage |", text)  # pipes/newlines/backticks neutralised
        self.assertIn("## Load test\nok", text)  # rest of the file kept

    def test_clean_passes_and_rerun_replaces(self):
        self.put("botbhai", zap([LOW]))
        self.put("jobcard", zap([]))
        self.assertEqual(Z.report(self.tmp, "2026-12-06"), 0)
        self.assertEqual(Z.report(self.tmp, "2026-12-07"), 0)
        text = self.mds[0].read_text()
        self.assertEqual(text.count(Z.START), 1)
        self.assertIn("2026-12-07", text); self.assertNotIn("2026-12-06", text)
        self.assertIn("No alerts.", self.mds[1].read_text())

    def test_known_medium_shows_reason(self):
        self.put("botbhai", zap([{"pluginid": "10055", "alert": "CSP: style-src unsafe-inline", "riskcode": "2", "count": "1"}]))
        self.put("jobcard", zap([]))
        self.assertEqual(Z.report(self.tmp), 0)
        self.assertIn("accepted: style=", self.mds[0].read_text())

    def test_missing_report(self):
        self.put("botbhai", zap([]))
        self.assertEqual(Z.report(self.tmp), 2)

    def test_garbage_fields(self):
        rows = Z.alerts({"site": [{"alerts": [{"riskcode": "x"}, {}]}]})
        self.assertEqual([r[0] for r in rows], ["Info", "Info"])
        self.assertEqual(Z.alerts({}), [])


class Serve(unittest.TestCase):
    def test_headers_from_netlify_toml(self):
        servers = Z.serve(port_shift=97, block=False)  # 8698/8699, away from a real scan
        try:
            def get(port, path):
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # localhost, never via a proxy
                with opener.open(f"http://127.0.0.1:{port}{path}") as r:
                    h = {k.lower(): v for k, v in r.headers.items()}
                    h["csp-count"] = len(r.headers.get_all("Content-Security-Policy") or [])
                    return r.status, h
            s, h = get(8698, "/dashboard.html")
            self.assertEqual(s, 200)
            self.assertEqual(h.get("x-frame-options"), "DENY")
            self.assertEqual(h["csp-count"], 2)  # site CSP + owner page frame-ancestors 'none', both enforced
            self.assertNotIn("strict-transport-security", h)
            self.assertIn("nosniff", h.get("x-content-type-options", ""))
            s, h = get(8699, "/index.html")
            self.assertEqual(s, 200)
            self.assertIn("default-src", h.get("content-security-policy", ""))
            self.assertNotIn("upgrade-insecure-requests", h["content-security-policy"])
        finally:
            for srv in servers: srv.shutdown()


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False, verbosity=1).result.wasSuccessful() else 1)
