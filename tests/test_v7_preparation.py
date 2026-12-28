import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from build_v6_report import build
from v7 import run_prospective


class PreparationTests(unittest.TestCase):
    def test_report_reproduces_committed_files(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)
            build(output)
            for path in output.iterdir():
                self.assertEqual(path.read_bytes(),(ROOT/"docs/audit-v6"/path.name).read_bytes())

    def test_modified_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            (path/"inputs_manifest.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"Manifest mismatch"):
                run_prospective.check(path)

    def test_freeze_source_hashes(self):
        seal=json.loads(run_prospective.SEAL.read_text())
        for name, expected in seal["source_sha256"].items():
            self.assertEqual(run_prospective.digest(ROOT/name),expected)
