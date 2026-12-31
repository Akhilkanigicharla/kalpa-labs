"""Tests for Kalpa Labs Brain Kaggle TPU/GPU compute dispatcher."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kaggle_tpu as K  # noqa: E402


class TestKaggleTpu(unittest.TestCase):
    def test_private_tpu_metadata(self):
        m = K.build_metadata("akhiltest", "gold-ml-train", "tpu")
        self.assertEqual(m["id"], "akhiltest/kalpa-gold-ml-brain")
        self.assertTrue(m["is_private"])
        self.assertTrue(m["enable_tpu"])
        self.assertFalse(m["enable_gpu"])

    def test_gpu_and_cpu_modes(self):
        g = K.build_metadata("akhiltest", "healthcheck", "gpu")
        self.assertTrue(g["enable_gpu"])
        self.assertFalse(g["enable_tpu"])
        c = K.build_metadata("akhiltest", "healthcheck", "cpu")
        self.assertFalse(c["enable_gpu"])
        self.assertFalse(c["enable_tpu"])

    def test_auth_env_supports_legacy_and_kgat(self):
        self.assertIsNone(K.auth_env({"KAGGLE_USERNAME": "", "KAGGLE_KEY": "short"}))
        leg = K.auth_env({"KAGGLE_USERNAME": "akhil", "KAGGLE_KEY": "a" * 32})
        self.assertEqual(leg["KAGGLE_USERNAME"], "akhil")
        self.assertNotIn("KAGGLE_API_TOKEN", leg)
        kg = K.auth_env({"KAGGLE_USERNAME": "akhil", "KAGGLE_KEY": "KGAT_" + "b" * 24})
        self.assertEqual(kg["KAGGLE_API_TOKEN"], "KGAT_" + "b" * 24)

    def test_prepare_writes_files(self):
        with tempfile.TemporaryDirectory() as td:
            K.prepare(td, "akhil", "gold-ml-train", "tpu")
            meta = json.load(open(os.path.join(td, "kernel-metadata.json"), encoding="utf-8"))
            self.assertTrue(meta["is_private"])
            self.assertTrue(os.path.exists(os.path.join(td, "run.py")))

    def test_unknown_task_rejected(self):
        with self.assertRaises(ValueError):
            K.build_metadata("akhil", "bad-task", "tpu")


if __name__ == "__main__":
    unittest.main()
