"""Tests for 00-hq/brain/product_watchdog.py (22-product zero-output & silent-failure watchdog)."""
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import product_watchdog as PW  # noqa: E402


class TestProductWatchdog(unittest.TestCase):
    def test_covers_exactly_22_products_and_all_present(self):
        self.assertEqual(len(PW.PRODUCTS_22), 22)
        self.assertEqual(len({p["id"] for p in PW.PRODUCTS_22}), 22)
        rep = PW.audit_company()
        self.assertEqual(rep["products_present"], 22, f"Missing artifacts: {rep['alerts']}")
        self.assertEqual(rep["high_alerts"], 0, f"Unexpected HIGH alerts: {rep['alerts']}")


if __name__ == "__main__":
    unittest.main()
