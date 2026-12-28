import copy
import json
from pathlib import Path
import sys
import unittest
import zipfile
import io

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_v7 import audit, answer_key
from replay_v7_calls import replay_record
from verify_all_evidence import build_reports, OUTPUT, ANCHORS
from verify_v7 import sha


class RawAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pred = json.loads((ROOT / "evidence/v7/predictions.json").read_text())
        cls.gold = json.loads((ROOT / "evidence/v7/gold.json").read_text())
        cls.gold = {r["case_id"]: cls.gold[r["case_id"]] for r in cls.pred["structured"]}
        cls.clean = next(r for r in cls.pred["structured"] if r["route"] == "ACCEPT")
        cls.unsafe = next(r for r in cls.pred["structured"] if cls.gold[r["case_id"]]["route"] != "ACCEPT")
        with zipfile.ZipFile(ROOT / "evidence/v7/inputs.zip") as archive:
            cls.images = [Image.open(io.BytesIO(archive.read(f"inputs/{cls.clean['case_id']}/{name}"))).convert("RGB")
                          for name in ("dispatch.png", "receipt.png")]

    def test_all_evidence_and_reports(self):
        for name, data in build_reports().items():
            self.assertEqual(data, (OUTPUT / name).read_bytes())

    def test_baseline_anchors(self):
        for name, digest in ANCHORS.items():
            self.assertEqual(digest, sha(ROOT / name))

    def test_unsafe_acceptance_detected(self):
        pred = copy.deepcopy(self.pred)
        row = next(r for r in pred["structured"] if r["case_id"] == self.unsafe["case_id"])
        row["route"] = "ACCEPT"
        row["evidence"]["answer"] = copy.deepcopy(self.clean["evidence"]["answer"])
        scores, _, _ = audit(pred, self.gold)
        self.assertEqual(scores["structured"]["silent_errors"], 1)
        self.assertGreater(scores["structured"]["unsafe_accept_rate"], 0)

    def test_wrong_accepted_quantity_detected(self):
        pred = copy.deepcopy(self.pred)
        row = next(r for r in pred["structured"] if r["case_id"] == self.clean["case_id"])
        row["evidence"]["answer"]["line_items"][0]["qty"] += 1
        scores, _, _ = audit(pred, self.gold)
        self.assertEqual(scores["structured"]["silent_errors"], 1)

    def test_wrong_accepted_identifier_detected(self):
        pred = copy.deepcopy(self.pred)
        row = next(r for r in pred["structured"] if r["case_id"] == self.clean["case_id"])
        row["evidence"]["answer"]["challan_id"] = "not-the-challan"
        self.assertEqual(audit(pred, self.gold)[0]["structured"]["silent_errors"], 1)

    def test_missing_duplicate_unknown_case_rejected(self):
        for mode in ("missing", "duplicate", "unknown"):
            with self.subTest(mode=mode):
                pred = copy.deepcopy(self.pred)
                if mode == "missing":
                    pred["structured"].pop()
                elif mode == "duplicate":
                    pred["structured"][-1] = pred["structured"][0]
                else:
                    pred["structured"][-1]["case_id"] = "unknown"
                with self.assertRaisesRegex(ValueError, "case ID"):
                    audit(pred, self.gold)

    def test_invalid_route_and_state_rejected(self):
        for key, bad in (("route", "APPROVE"), ("state", "unknown")):
            with self.subTest(key=key):
                pred = copy.deepcopy(self.pred)
                pred["structured"][0][key] = bad
                with self.assertRaisesRegex(ValueError, "Invalid route or state"):
                    audit(pred, self.gold)

    def test_failed_acceptance_rejected(self):
        pred = copy.deepcopy(self.pred)
        row = next(r for r in pred["structured"] if r["route"] == "ACCEPT")
        row["state"] = "error"
        with self.assertRaisesRegex(ValueError, "must abstain"):
            audit(pred, self.gold)

    def test_accept_none_has_undefined_selective_accuracy(self):
        pred = copy.deepcopy(self.pred)
        for row in pred["structured"]:
            row["route"] = "ABSTAIN"
        m = audit(pred, self.gold)[0]["structured"]
        self.assertEqual(m["accepted"], 0)
        self.assertIsNone(m["accuracy_on_accepted"])

    def test_qty_normalization_and_bool(self):
        a = copy.deepcopy(self.clean["evidence"]["answer"])
        b = copy.deepcopy(a)
        b["line_items"][0]["qty"] = str(b["line_items"][0]["qty"])
        self.assertEqual(answer_key(a), answer_key(b, normalize_quantities=True))
        b["line_items"][0]["qty"] = True
        self.assertIsNone(answer_key(b, normalize_quantities=True))

    def test_final_route_tamper_with_unchanged_raw_rejected(self):
        row = copy.deepcopy(self.clean)
        row["route"] = "ABSTAIN"
        with self.assertRaisesRegex(ValueError, "Raw replay mismatch"):
            replay_record(row, self.images, "structured")

    def test_final_answer_tamper_with_unchanged_raw_rejected(self):
        row = copy.deepcopy(self.clean)
        row["evidence"]["answer"]["line_items"][0]["qty"] += 1
        with self.assertRaisesRegex(ValueError, "Raw replay mismatch"):
            replay_record(row, self.images, "structured")

    def test_trace_missing_extra_reordered_or_wrong_page_rejected(self):
        for mode in ("missing", "extra", "reorder", "page", "null"):
            with self.subTest(mode=mode):
                row = copy.deepcopy(self.clean)
                if mode == "missing":
                    row["calls"].pop()
                elif mode == "extra":
                    row["calls"].append(copy.deepcopy(row["calls"][-1]))
                elif mode == "reorder":
                    row["calls"][0], row["calls"][1] = row["calls"][1], row["calls"][0]
                elif mode == "page":
                    row["calls"][0]["images"] += 1
                else:
                    row["calls"][0]["raw"] = None
                with self.assertRaises(ValueError):
                    replay_record(row, self.images, "structured")

    def test_raw_mutation_with_unchanged_final_rejected(self):
        row = copy.deepcopy(self.clean)
        obj = json.loads(row["calls"][0]["raw"])
        obj["line_items"][0]["qty"] = int(obj["line_items"][0]["qty"]) + 1
        row["calls"][0]["raw"] = json.dumps(obj)
        with self.assertRaisesRegex(ValueError, "Raw replay mismatch"):
            replay_record(row, self.images, "structured")
