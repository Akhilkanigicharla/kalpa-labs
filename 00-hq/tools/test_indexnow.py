import io, json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import indexnow as ix  # noqa: E402


class Resp(io.BytesIO):
    status = 200
    def __enter__(self): return self
    def __exit__(self, *a): pass


class IndexNow(unittest.TestCase):
    def test_one_key_file_and_sitemap_urls_on_our_host(self):
        k = ix.key()
        us = ix.urls()
        self.assertTrue(us and all(u.startswith("https://kalpalabs.dpdns.org/") for u in us))
        self.assertIn("https://kalpalabs.dpdns.org/kits/notes/", us)
        self.assertEqual(ix.body(k, us)["keyLocation"], f"https://kalpalabs.dpdns.org/{k}.txt")

    def test_nothing_sent_until_the_key_file_is_live(self):
        sent = []
        def get(req, timeout=0):
            if isinstance(req, str):
                raise OSError("404")
            sent.append(req)
        self.assertEqual(ix.main(get), 0)
        self.assertEqual(sent, [])

    def test_submits_when_live(self):
        k, sent = ix.key(), []
        def get(req, timeout=0):
            if isinstance(req, str):
                return Resp(k.encode())
            sent.append(json.loads(req.data))
            return Resp(b"")
        ix.main(get)
        self.assertEqual(sent[0]["key"], k)


if __name__ == "__main__":
    unittest.main()
