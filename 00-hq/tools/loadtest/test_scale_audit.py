"""Tests for Kalpa Labs 5-pillar scale audit and Locust 10->100->1,000 ramp suite."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import locustfile  # noqa: E402
import scale_audit  # noqa: E402


class TestScaleSuite(unittest.TestCase):
    def test_scale_audit_passes_all_worlds(self):
        res = scale_audit.run_audit()
        self.assertTrue(res["ok"], f"Scale audit failed: {res['fails']}")
        self.assertGreaterEqual(res["checked_schemas"], 5)
        self.assertGreaterEqual(res["checked_configs"], 7)

    def test_locust_ramp_stages_10_100_1000(self):
        users = [s["users"] for s in locustfile.STAGES]
        self.assertEqual(users, [10, 100, 1000])
        self.assertGreaterEqual(len(locustfile.ROUTES), 8)

    def test_locust_shape_tick(self):
        shape = locustfile.Ramp10_100_1000Shape()
        shape.get_run_time = lambda: 10
        self.assertEqual(shape.tick(), (10, 5))
        shape.get_run_time = lambda: 100
        self.assertEqual(shape.tick(), (100, 20))
        shape.get_run_time = lambda: 200
        self.assertEqual(shape.tick(), (1000, 100))
        shape.get_run_time = lambda: 999
        self.assertIsNone(shape.tick())


if __name__ == "__main__":
    unittest.main()
