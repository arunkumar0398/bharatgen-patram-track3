import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from verify_audit import verify_audit
from verify_evidence import verify_evidence


class LinkageTests(unittest.TestCase):
    def test_all_methods_match(self):
        self.assertEqual(len(verify_audit(ROOT / "evidence/v6", ROOT / "references/labels.json")), 4)

    def test_normalized_tamper_even_with_updated_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "v6"
            shutil.copytree(ROOT / "evidence/v6", dest)
            p = dest / "normalized_answers.json"
            data = json.loads(p.read_text())
            data["single_original"][0]["route"] = "ABSTAIN"
            p.write_text(json.dumps(data))
            prov = dest / "provenance.json"
            meta = json.loads(prov.read_text())
            meta["files_sha256"][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
            prov.write_text(json.dumps(meta))
            with self.assertRaises(ValueError):
                verify_evidence(dest)

    def test_linkage_check_detects_disagreement(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "v6"
            shutil.copytree(ROOT / "evidence/v6", dest)
            p = dest / "normalized_answers.json"
            data = json.loads(p.read_text())
            data["single_original"][0]["route"] = "ABSTAIN"
            p.write_text(json.dumps(data))
            with patch("verify_audit.verify_evidence"):
                with self.assertRaisesRegex(ValueError, "Raw and normalized"):
                    verify_audit(dest, ROOT / "references/labels.json")

    def test_score_disagreement_blocks(self):
        from audit_v6 import audit_decisions
        def changed(*args):
            result = audit_decisions(*args)
            result["single_original"]["silent_errors"] += 1
            return result
        with patch("verify_audit.audit_decisions", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "Metric mismatch"):
                verify_audit(ROOT / "evidence/v6", ROOT / "references/labels.json")
