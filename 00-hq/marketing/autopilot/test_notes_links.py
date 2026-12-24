"""Only our two checked free notes pages may close an audience post; every other address is still held."""
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import autopilot as ap  # noqa: E402
import notes_links  # noqa: E402

CFG = {"areas": []}
BODY = ("Three things to keep straight for revision today.\n\n1. Read one topic.\n2. Close the book and recall it.\n"
        "3. Check what you missed.\n\nSave this for revision.\n")


class NotesLinks(unittest.TestCase):
    def held(self, url):
        return [p for p in ap.lint(BODY + url, "verified", 4000, None, CFG) if "links somewhere else" in p]

    def test_the_two_notes_pages_pass(self):
        for url in sorted(notes_links.ALLOWED):
            self.assertEqual(self.held(url), [], url)
            self.assertTrue(notes_links.ok(url + ".", None))

    def test_any_other_address_is_still_held(self):
        for url in ("https://kalpalabs.dpdns.org/kits/notes/",            # the index, not a listed page
                    "https://kalpalabs.dpdns.org/kits/notes/ssc-cgl/",     # a real page that is not listed
                    "https://kalpalabs.dpdns.org/kits/notes/gate-2027-cs/x",
                    "http://kalpalabs.dpdns.org/kits/notes/gate-2027-cs/",  # http, not https
                    "https://kalpalabs.dpdns.org.evil.example/kits/notes/tgpsc-group3/",
                    "https://example.com/"):
            self.assertTrue(self.held(url), url)
            self.assertFalse(notes_links.ok(url, None), url)

    def test_slot_link_still_allowed(self):
        self.assertTrue(notes_links.ok("https://t.me/kalpalabs", "https://t.me/kalpalabs"))
        self.assertFalse(notes_links.ok("https://t.me/other", "https://t.me/kalpalabs"))


if __name__ == "__main__":
    unittest.main()
