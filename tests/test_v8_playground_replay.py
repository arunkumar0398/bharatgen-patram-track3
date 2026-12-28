import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from v8.replay_playground import CAPTURE, CAPTURE_SHA256, replay, score, sha

class ReplayTests(unittest.TestCase):
    def setUp(self):
        raw = CAPTURE.read_bytes()
        self.assertEqual(sha(raw), CAPTURE_SHA256)
        self.capture = json.loads(raw)

    def test_actual_capture(self):
        rows = replay(self.capture)
        self.assertEqual(score(rows, self.capture["post_capture_gold"]), {
            "total": 8, "schema_valid": 0, "strict_correct": 0,
            "label_only_correct": 6, "false_present": 0, "non_present": 5,
            "unclear_correct": 0, "unclear_total": 2, "review": 8, "document_accepts": 0})

    def test_replay_without_gold(self):
        self.capture.pop("post_capture_gold")
        self.assertEqual(len(replay(self.capture)), 8)

    def test_mutations_refused(self):
        for mutate in (
            lambda x: x["captures"].pop(),
            lambda x: x["captures"].append(copy.deepcopy(x["captures"][0])),
            lambda x: x["inputs"][0].update(crop_sha256="0"*64),
            lambda x: x.update(prompt="tampered"),
        ):
            with self.subTest(mutation=mutate):
                capture = copy.deepcopy(self.capture)
                mutate(capture)
                with self.assertRaises(ValueError):
                    replay(capture)

    def test_mismatched_gold_refused(self):
        gold = dict(self.capture["post_capture_gold"])
        gold.pop(next(iter(gold)))
        with self.assertRaises(ValueError):
            score(replay(self.capture), gold)
