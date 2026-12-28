import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_v6 import audit_decisions
from evidence_report import summarize, zero_error_upper
from verify_evidence import verify_evidence


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.labels = json.loads((ROOT / "references/labels.json").read_text())["holdout"]
        self.pred = json.loads((ROOT / "evidence/v6/normalized_answers.json").read_text())

    def test_published_counts(self):
        a = audit_decisions(self.pred, self.labels)
        self.assertEqual(a["structured"]["confusion"], [[3, 0, 1], [0, 8, 2], [0, 1, 5]])
        self.assertEqual(a["single_strong"]["silent_errors"], 16)
        self.assertIsNone(a["verified"]["accuracy_on_accepted"])
        self.assertEqual(summarize(a)["structured"]["clean_recall"], .75)

    def test_wrong_quantity(self):
        row = next(r for r in self.pred["structured"] if r["route"] == "ACCEPT")
        row["answer"]["line_items"][0]["qty"] += 1
        self.assertEqual(audit_decisions(self.pred, self.labels)["structured"]["silent_errors"], 1)

    def test_duplicate(self):
        self.pred["structured"].append(copy.deepcopy(self.pred["structured"][0]))
        with self.assertRaises(ValueError):
            audit_decisions(self.pred, self.labels)

    def test_failed_accept(self):
        row = next(r for r in self.pred["structured"] if r["route"] == "ACCEPT")
        row["state"] = "failed"
        with self.assertRaises(ValueError):
            audit_decisions(self.pred, self.labels)

    def test_bound(self):
        self.assertAlmostEqual(zero_error_upper(20), .13910834)
        self.assertIsNone(zero_error_upper(0))
        with self.assertRaises(ValueError):
            zero_error_upper(-1)

    def test_evidence(self):
        verify_evidence(ROOT / "evidence/v6")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                verify_evidence(Path(d))
