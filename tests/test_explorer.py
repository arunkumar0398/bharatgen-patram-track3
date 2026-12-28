import base64
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from explore import dataset


class ExplorerTest(unittest.TestCase):
    def test_offline_payload(self):
        payload = dataset()
        cases = payload["cases"]
        self.assertEqual(len(cases), 60)
        self.assertEqual(len(payload["csv"].splitlines()), 121)
        for method in ("structured", "single_strong"):
            metrics = payload["v7"][method]
            for key in ("silent_error", "false_alarm"):
                self.assertEqual(sum(int(c[method][key]) for c in cases), metrics[key + "s"])
            for c in cases:
                self.assertEqual(c[method]["trace"]["case_id"], c["id"])
                self.assertEqual(c[method]["actual_route"], c[method]["trace"]["route"])
        for c in cases:
            for digest, encoded in c["images"].values():
                self.assertEqual(hashlib.sha256(base64.b64decode(encoded)).hexdigest(), digest)
