import os
import sys
import tempfile
import unittest
import shutil
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store_rules

class TestStoreRules(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def write_file(self, path, content):
        full_path = os.path.join(self.tmpdir, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

    def test_clean_manifest(self):
        manifest = {
            "manifest_version": 3,
            "name": "Test",
            "version": "1.0.0.0",
            "description": "Clean",
            "permissions": ["storage"]
        }
        self.write_file("manifest.json", json.dumps(manifest))
        self.write_file("icon128.png", "fake-png")
        findings = store_rules.check(self.tmpdir)
        self.assertEqual(findings, [])

    def test_manifest_missing(self):
        findings = store_rules.check(self.tmpdir)
        self.assertEqual(findings[0], ("FAIL", "manifest.json missing"))

    def test_manifest_invalid_json(self):
        self.write_file("manifest.json", "{ invalid }")
        findings = store_rules.check(self.tmpdir)
        self.assertEqual(findings[0], ("FAIL", "manifest.json not valid JSON"))

    def test_manifest_version_fail(self):
        manifest = {"manifest_version": 2, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "manifest_version must be 3") for f in findings))

    def test_name_missing(self):
        manifest = {"manifest_version": 3, "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "name missing") for f in findings))

    def test_version_missing(self):
        manifest = {"manifest_version": 3, "name": "T"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "version missing") for f in findings))

    def test_version_format_fail(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.2.3.4.5"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any("version must be 1 to 4" in f[1] for f in findings))

    def test_permission_all_urls(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0", "permissions": ["<all_urls>"]}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "permission <all_urls> forbidden") for f in findings))

    def test_permission_http_star(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0", "host_permissions": ["http://*/*"]}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "permission http://*/* forbidden") for f in findings))

    def test_csp_unsafe_eval(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0", "content_security_policy": {"extension_pages": "script-src 'self' unsafe-eval"}}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "unsafe-eval forbidden in CSP") for f in findings))

    def test_csp_http_src(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0", "content_security_policy": "script-src http://local"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("FAIL", "http(s) address forbidden in CSP script-src") for f in findings))

    def test_description_warn(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0", "description": "A" * 133}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("WARN", "description too long") for f in findings))

    def test_description_missing_warn(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("WARN", "description missing") for f in findings))

    def test_permission_warn(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0", "permissions": ["history"]}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("WARN", "permission history requires written reason") for f in findings))

    def test_icon_warn(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("WARN", "no 128 icon") for f in findings))

    def test_map_warn(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        self.write_file("test.js.map", "{}")
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any(f == ("WARN", ".map file present") for f in findings))

    def test_js_eval_fail(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        self.write_file("test.js", "ev" + "al('1+1')")
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any("unsafe eval in test.js" in f[1] for f in findings))

    def test_js_function_fail(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        self.write_file("test.js", "new Func" + "tion('return 1')")
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any("unsafe eval in test.js" in f[1] for f in findings))

    def test_js_import_fail(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        self.write_file("test.js", "importScripts('" + "ht" + "tp://local/s.js')")
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any("remote script in test.js" in f[1] for f in findings))

    def test_html_script_fail(self):
        manifest = {"manifest_version": 3, "name": "T", "version": "1.0.0.0"}
        self.write_file("manifest.json", json.dumps(manifest))
        self.write_file("test.html", '<script src="' + "ht" + 'tp://local/s.js"></script>')
        findings = store_rules.check(self.tmpdir)
        self.assertTrue(any("remote script in test.html" in f[1] for f in findings))

if __name__ == "__main__":
    unittest.main()
