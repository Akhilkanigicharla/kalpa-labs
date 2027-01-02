import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_security_headers

class TestGenerateSecurityHeaders(unittest.TestCase):
    def test_generate_headers(self):
        """Test that the script creates the _headers file with the correct content."""
        with tempfile.TemporaryDirectory() as tmpdir:
            generate_security_headers.generate_security_headers(tmpdir)
            headers_path = os.path.join(tmpdir, "_headers")
            self.assertTrue(os.path.exists(headers_path))
            with open(headers_path, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIn("Content-Security-Policy: frame-ancestors 'self'", content)
            self.assertIn("X-Content-Type-Options: nosniff", content)
            self.assertIn("Permissions-Policy: geolocation=()", content)

    def test_creates_missing_directories(self):
        """Test that the script creates nested missing directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_dir = os.path.join(tmpdir, "deep", "path", "to", "dist")
            generate_security_headers.generate_security_headers(nested_dir)
            self.assertTrue(os.path.exists(os.path.join(nested_dir, "_headers")))

    def test_idempotency(self):
        """Test that running the script multiple times is idempotent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            generate_security_headers.generate_security_headers(tmpdir)
            generate_security_headers.generate_security_headers(tmpdir)
            headers_path = os.path.join(tmpdir, "_headers")
            self.assertTrue(os.path.exists(headers_path))
            with open(headers_path, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIn("X-Content-Type-Options: nosniff", content)

if __name__ == "__main__":
    unittest.main()
