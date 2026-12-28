import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from verify_v7 import EVIDENCE, sha, verify


class V7EvidenceTests(unittest.TestCase):
    def test_saved_evidence_reproduces(self):
        with contextlib.redirect_stdout(io.StringIO()):
            metrics = verify()
        self.assertEqual(metrics["structured"]["silent_errors"], 0)
        self.assertEqual(metrics["structured"]["accepted"], 11)
        self.assertEqual(metrics["single_strong"]["silent_errors"], 32)

    def test_prediction_mutation_rejected_even_if_outer_hash_updated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            shutil.copytree(EVIDENCE, p, dirs_exist_ok=True)
            pred = p / "predictions.json"
            raw = json.loads(pred.read_text())
            raw["structured"][0]["route"] = "ABSTAIN"
            pred.write_text(json.dumps(raw))
            hashes = json.loads((p / "SHA256SUMS.json").read_text())
            hashes["predictions.json"] = sha(pred)
            (p / "SHA256SUMS.json").write_text(json.dumps(hashes))
            with self.assertRaisesRegex(ValueError, "Incomplete or changed capture"):
                verify(p)

    def test_metric_tampering_rejected_even_if_outer_hash_updated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            shutil.copytree(EVIDENCE, p, dirs_exist_ok=True)
            metrics = p / "metrics.json"
            data = json.loads(metrics.read_text())
            data["structured"]["accepted"] = 60
            metrics.write_text(json.dumps(data))
            hashes = json.loads((p / "SHA256SUMS.json").read_text())
            hashes["metrics.json"] = sha(metrics)
            (p / "SHA256SUMS.json").write_text(json.dumps(hashes))
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, "Published metrics differ"):
                    verify(p)

    def test_gold_mutation_rejected_even_if_outer_hash_updated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            shutil.copytree(EVIDENCE, p, dirs_exist_ok=True)
            gold = p / "gold.json"
            data = json.loads(gold.read_text())
            data[next(iter(data))]["route"] = "ABSTAIN"
            gold.write_text(json.dumps(data))
            hashes = json.loads((p / "SHA256SUMS.json").read_text())
            hashes["gold.json"] = sha(gold)
            (p / "SHA256SUMS.json").write_text(json.dumps(hashes))
            with self.assertRaisesRegex(ValueError, "Gold mismatch"):
                verify(p)

    def test_extra_archive_member_rejected_even_if_outer_hash_updated(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            shutil.copytree(EVIDENCE, p, dirs_exist_ok=True)
            bundle = p / "inputs.zip"
            with zipfile.ZipFile(bundle, "a") as archive:
                archive.writestr("unexpected.json", "{}")
            hashes = json.loads((p / "SHA256SUMS.json").read_text())
            hashes["inputs.zip"] = sha(bundle)
            (p / "SHA256SUMS.json").write_text(json.dumps(hashes))
            with self.assertRaisesRegex(ValueError, "Unexpected or missing archive members"):
                verify(p)
