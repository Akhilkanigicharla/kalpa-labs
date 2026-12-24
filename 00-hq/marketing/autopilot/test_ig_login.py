"""Instagram API with Unified Login (ig_login.py), with fake tokens only. Run: python3 test_ig_login.py"""
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import autopilot as ap
import ig_login

TOKEN = "FAKE-system-user-token-" + "x" * 20


class FakeHTTP:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, **kw):
        self.calls.append((method, url, kw))
        if url.endswith("/content_publishing_limit"):
            return {"data": [{"quota_usage": 3}]}
        if url.endswith("/media"):
            return {"id": "container9"}
        if url.endswith("/media_publish"):
            return {"id": "post9"}
        if "refresh_access_token" in url:
            return {"access_token": "new", "expires_in": 5184000}
        return {}


class UnifiedLogin(unittest.TestCase):
    def setUp(self):
        self.fake, self.was, self.state = FakeHTTP(), ap.HTTP, ap.STATE
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        ap.HTTP, ap.STATE = self.fake, self.tmp / "state.json"  # refresh() saves state: never the real file

    def tearDown(self):
        ap.HTTP, ap.STATE = self.was, self.state
        shutil.rmtree(self.tmp)

    def item(self, **kw):
        return {"id": "20261226-x", "text": "A study tip.", "image": "00-hq/m/x.jpg", **kw}

    def test_new_apps_post_through_graph_facebook_com(self):
        env = {"IG_ACCESS_TOKEN": TOKEN, "IG_USER_ID": "17841400000000001"}
        self.assertEqual(ap.post_instagram(self.item(), {}, env)["id"], "post9")
        urls = [u for _, u, _ in self.fake.calls]
        self.assertEqual(urls, ["https://graph.facebook.com/v23.0/17841400000000001/content_publishing_limit",
                                "https://graph.facebook.com/v23.0/17841400000000001/media",
                                "https://graph.facebook.com/v23.0/17841400000000001/media_publish"])
        self.assertFalse(any("graph.instagram.com" in u for u in urls))
        create = self.fake.calls[1][2]["form"]
        self.assertEqual(create["access_token"], TOKEN)
        self.assertTrue(create["image_url"].startswith(ap.RAW))
        self.assertEqual(self.fake.calls[2][2]["form"]["creation_id"], "container9")

    def test_old_apps_can_keep_the_instagram_login_path(self):
        env = {"IG_ACCESS_TOKEN": TOKEN, "IG_USER_ID": "17", "IG_LOGIN": "instagram"}
        ap.post_instagram(self.item(), {}, env)
        self.assertTrue(all(u.startswith("https://graph.instagram.com/v23.0/17/") for _, u, _ in self.fake.calls))

    def test_a_wrong_account_id_is_refused_before_any_call(self):
        for uid in ("", "@kalpalabs", "17/../me"):
            with self.assertRaises(RuntimeError):
                ap.post_instagram(self.item(), {}, {"IG_ACCESS_TOKEN": TOKEN, "IG_USER_ID": uid})
        self.assertFalse(any(u.endswith("/media") for _, u, _ in self.fake.calls))

    def test_the_new_token_is_not_sent_to_the_old_refresh_endpoint(self):
        out = ap.refresh({"IG_ACCESS_TOKEN": TOKEN})
        self.assertNotIn("IG_ACCESS_TOKEN", out)
        self.assertFalse(any("refresh_access_token" in u for _, u, _ in self.fake.calls))
        self.assertIn("IG_ACCESS_TOKEN", ap.refresh({"IG_ACCESS_TOKEN": TOKEN, "IG_LOGIN": "instagram"}))

    def test_whoami_reads_assigned_accounts(self):
        seen = []

        def get(url):
            seen.append(url)
            return {"data": [{"id": "17841400000000001", "username": "kalpalabs"}]}
        self.assertEqual(ig_login.whoami({"IG_ACCESS_TOKEN": TOKEN}, get),
                         [{"id": "17841400000000001", "username": "kalpalabs"}])
        self.assertTrue(seen[0].startswith("https://graph.facebook.com/v23.0/me/assigned_instagram_accounts?"))
        with self.assertRaises(RuntimeError):
            ig_login.whoami({}, get)


if __name__ == "__main__":
    unittest.main()
