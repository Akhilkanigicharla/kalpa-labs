"""Tests for A179 nuclei_scan.py (run: python3 00-hq/tools/test_nuclei_scan.py)."""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nuclei_scan as n

ALLOW = {"hq-site": "https://kalpalabs.dpdns.org/",
         "tab-lifeboat-site": "https://akhilkanigicharla.github.io/kalpa-labs/"}


def line(sev, tid="x", at="https://kalpalabs.dpdns.org/", name="Thing"):
    return json.dumps({"template-id": tid, "info": {"name": name, "severity": sev}, "matched-at": at})


class Target(unittest.TestCase):
    def test_name_resolves(self):
        self.assertEqual(n.target("hq-site", ALLOW), "https://kalpalabs.dpdns.org/")

    def test_url_inside_allowed_prefix(self):
        self.assertEqual(n.target("https://kalpalabs.dpdns.org/kits/", ALLOW), "https://kalpalabs.dpdns.org/kits/")
        self.assertEqual(n.target("https://akhilkanigicharla.github.io/kalpa-labs/x", ALLOW),
                         "https://akhilkanigicharla.github.io/kalpa-labs/x")

    def test_refuses_non_kalpa(self):
        bad = ["https://example.com/", "https://google.com", "unknown-site",
               "http://kalpalabs.dpdns.org/",                      # not https
               "https://kalpalabs.dpdns.org.evil.com/",            # look-alike host
               "https://evil.com/?u=https://kalpalabs.dpdns.org/", # Kalpa only in the query
               "https://akhilkanigicharla.github.io/other-repo/",  # same host, other path
               "https://akhilkanigicharla.github.io/kalpa-labs-x/",
               "https://user@kalpalabs.dpdns.org/",                # userinfo
               "https://kalpalabs.dpdns.org:8443/",                # other port
               "https://kalpalabs.dpdns.org/../",
               "https://1.1.1.1/", "", " ", "hq-site\nhttps://example.com", "https://kalpalabs.dpdns.org/ x"]
        for t in bad:
            with self.assertRaises(ValueError, msg=t):
                n.target(t, ALLOW)

    def test_real_allow_list_is_kalpa_only(self):
        allow = n.load_allow()
        self.assertIn("hq-site", allow)
        for url in allow.values():
            self.assertTrue(url.startswith("https://"), url)
            host = url.split("/")[2]
            self.assertTrue(host.endswith("kalpalabs.dpdns.org") or host == "kalpa-labs.netlify.app"
                            or url.startswith("https://akhilkanigicharla.github.io/kalpa-labs/"), url)


class Report(unittest.TestCase):
    def run_report(self, text):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
            f.write(text)
        try:
            return n.report(f.name, "hq-site", "https://kalpalabs.dpdns.org/", "2026-12-07")
        finally:
            os.unlink(f.name)

    def test_empty_passes(self):
        md, fail = self.run_report("")
        self.assertFalse(fail)
        self.assertIn("No findings", md)

    def test_missing_file_fails(self):
        md, fail = n.report("/nonexistent/x.jsonl", "hq-site", "u", "d")
        self.assertTrue(fail)
        self.assertIn("did not finish", md)

    def test_low_and_info_pass(self):
        md, fail = self.run_report(line("info") + "\n" + line("low", "hdr") + "\n")
        self.assertFalse(fail)
        self.assertIn("| low | hdr |", md)

    def test_medium_or_more_fails(self):
        for sev in ("medium", "high", "critical", "HIGH"):
            md, fail = self.run_report(line("info") + "\n" + line(sev) + "\n")
            self.assertTrue(fail, sev)
            self.assertIn("FAIL", md)

    def test_hostile_text_is_escaped_and_bad_lines_counted(self):
        md, fail = self.run_report(line("low", "a|b", name="<script>x</script>|`") + "\nnot json\n{}\n")
        self.assertIn("a\\|b", md)
        self.assertNotIn("<script>", md)
        self.assertIn("2 unreadable", md)
        self.assertFalse(fail)

    def test_sorted_worst_first(self):
        md, _ = self.run_report(line("low", "l") + "\n" + line("critical", "c") + "\n")
        self.assertLess(md.index("| critical |"), md.index("| low |"))


class CheckLog(unittest.TestCase):
    """Run #4 (7 Dec) was green after executing 1 template: a fake pass."""
    def test_real_scan_passes(self):
        log = "[INF] Templates loaded for current scan: 1650\n[INF] Executing 1650 signed templates\n"
        self.assertEqual(n.check_log(log), "")

    def test_one_template_fails(self):
        log = ("[INF] Templates loaded for current scan: 6941\n[INF] Executing 6941 signed templates\n"
               "[INF] Executing 1 templates on https://kalpalabs.dpdns.org/\n")
        self.assertIn("only 1", n.check_log(log))

    def test_no_templates_fails(self):
        self.assertIn("no templates", n.check_log("[INF] Targets loaded for current scan: 1\n"))
        self.assertIn("no templates", n.check_log("[INF] Templates loaded for current scan: 0\n"))

    def test_unresponsive_fails(self):
        log = ("[INF] Executing 1650 signed templates\n"
               "[INF] Skipped kalpalabs.dpdns.org:443 from target list as found unresponsive 31 times\n")
        self.assertIn("stopped answering", n.check_log(log))

    def test_parts_add_up(self):
        """Run #5: one 45-min scan hit 200 host errors; parts get their own budget."""
        log = ("== part misconfig ==\n[INF] Executing 80 signed templates\n"
               "== part tls-dns ==\n[INF] Executing 40 signed templates\n")
        self.assertEqual(n.check_log(log), "")

    def test_empty_part_fails(self):
        log = ("== part misconfig ==\n[INF] Executing 900 signed templates\n"
               "== part tls-dns ==\n[INF] Targets loaded for current scan: 1\n")
        self.assertIn("tls-dns: no templates", n.check_log(log))

    def test_one_part_unresponsive_fails(self):
        log = ("== part a ==\n[INF] Executing 900 signed templates\n"
               "== part b ==\n[INF] Executing 90 signed templates\n"
               "[INF] Skipped x:443 from target list as found unresponsive 200 times\n")
        self.assertIn("b: scan incomplete", n.check_log(log))


class WaitUp(unittest.TestCase):
    """Run #6: Netlify stopped answering the runner after ~1,100 requests; wait it out between parts."""
    def run_wait(self, answers):
        calls, naps = [], []
        def fetch(url):
            calls.append(url)
            a = answers[len(calls) - 1]
            if isinstance(a, Exception):
                raise a
            return a
        ok = n.wait_up("https://x/", tries=len(answers), first=10, cap=40, fetch=fetch, sleep=naps.append)
        return ok, calls, naps

    def test_answers_at_once(self):
        ok, calls, naps = self.run_wait([200])
        self.assertTrue(ok); self.assertEqual(naps, [])

    def test_backs_off_then_answers(self):
        ok, calls, naps = self.run_wait([OSError("timeout"), 503, 429, 200])
        self.assertTrue(ok); self.assertEqual(naps, [10, 20, 40])

    def test_backoff_is_capped_and_gives_up(self):
        ok, calls, naps = self.run_wait([OSError("x")] * 5)
        self.assertFalse(ok); self.assertEqual(naps, [10, 20, 40, 40])

    def test_404_counts_as_answering(self):
        ok, _, _ = self.run_wait([404])
        self.assertTrue(ok)

    def test_waitup_cli_refuses_non_kalpa(self):
        self.assertEqual(n.main(["waitup", "https://evil.example/"]), 2)


if __name__ == "__main__":
    unittest.main()
