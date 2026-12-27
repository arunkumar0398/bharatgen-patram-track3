"""Focused negative controls for the evaluator, not fresh model inference."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluate_v3 import score
from score_fresh import METHODS, rescore


class EvaluatorMutationTests(unittest.TestCase):
    def setUp(self):
        self.answer = {
            "school_code": "SYN-TEST",
            "challan_id": "CH-TEST",
            "line_items": [{
                "book_code": "BK-01", "title": "Math", "class": "6",
                "language": "English", "edition": "2026", "qty": 10,
            }],
        }
        self.labels = {
            "CLEAN": {"route": "ACCEPT", "answer": copy.deepcopy(self.answer)},
            "UNSAFE": {"route": "SEND_FOR_REVIEW", "answer": None},
        }
        self.records = [
            {"case_id": "CLEAN", "route": "ACCEPT", "state": "complete",
             "evidence": {"answer": copy.deepcopy(self.answer)}, "seconds": 0, "calls": []},
            {"case_id": "UNSAFE", "route": "SEND_FOR_REVIEW", "state": "complete",
             "evidence": {}, "seconds": 0, "calls": []},
        ]

    def test_correct_fixture_has_no_silent_errors(self):
        metrics = score(self.records, self.labels)
        self.assertEqual(metrics["silent_errors"], 0)
        self.assertEqual(metrics["accuracy_on_accepted"], 1)
        self.assertEqual(metrics["routing_accuracy"], 1)

    def test_unsafe_route_mutation_counts_silent_error(self):
        self.records[1]["route"] = "ACCEPT"
        self.records[1]["evidence"]["answer"] = copy.deepcopy(self.answer)
        metrics = score(self.records, self.labels)
        self.assertEqual(metrics["silent_errors"], 1)
        self.assertEqual(metrics["unsafe_accept_rate"], 1)
        self.assertEqual(metrics["routing_accuracy"], 0.5)

    def assert_bad_accepted_answer(self):
        metrics = score(self.records, self.labels)
        self.assertEqual(metrics["silent_errors"], 1)
        self.assertEqual(metrics["accuracy_on_accepted"], 0)
        # An unchanged route can still conceal an incorrect accepted answer.
        self.assertEqual(metrics["routing_accuracy"], 1)

    def test_quantity_mutation_counts_silent_error(self):
        self.records[0]["evidence"]["answer"]["line_items"][0]["qty"] = 11
        self.assert_bad_accepted_answer()

    def test_missing_required_field_counts_silent_error(self):
        del self.records[0]["evidence"]["answer"]["school_code"]
        self.assert_bad_accepted_answer()

    def test_wrong_book_code_counts_silent_error(self):
        self.records[0]["evidence"]["answer"]["line_items"][0]["book_code"] = "WRONG"
        self.assert_bad_accepted_answer()

    def test_all_abstain_does_not_claim_perfect_accuracy(self):
        for record in self.records:
            record["route"] = "ABSTAIN"
        metrics = score(self.records, self.labels)
        self.assertEqual(metrics["coverage"], 0)
        self.assertIsNone(metrics["accuracy_on_accepted"])
        self.assertEqual(metrics["silent_errors"], 0)
        self.assertEqual(metrics["false_alarms"], 1)

    def assert_invalid_prediction_set(self, rows):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            predictions = root / "predictions.json"
            labels = root / "labels.json"
            out = root / "scored"
            all_methods = {method: copy.deepcopy(self.records) for method in METHODS}
            all_methods["structured"] = rows
            predictions.write_text(json.dumps(all_methods))
            labels.write_text(json.dumps({"holdout": self.labels}))
            with self.assertRaisesRegex(ValueError, "Incomplete or duplicate case IDs: structured"):
                rescore(predictions, labels, out)
            self.assertFalse(out.exists())

    def test_duplicate_prediction_rejected(self):
        self.assert_invalid_prediction_set(self.records + [copy.deepcopy(self.records[0])])

    def test_missing_prediction_rejected(self):
        self.assert_invalid_prediction_set(self.records[:1])

    def test_saved_v6_replay_is_byte_identical_and_read_only(self):
        predictions = ROOT / "evidence/v6/predictions.json"
        expected = ROOT / "evidence/v6/metrics.json"
        labels = ROOT / "references/labels.json"
        original_bytes = predictions.read_bytes()
        original_labels = labels.read_bytes()
        original_metrics = expected.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            rescore(predictions, labels, out)
            self.assertEqual((out / "metrics.json").read_bytes(), original_metrics)
        self.assertEqual(predictions.read_bytes(), original_bytes)
        self.assertEqual(labels.read_bytes(), original_labels)
        self.assertEqual(expected.read_bytes(), original_metrics)


if __name__ == "__main__":
    unittest.main()
