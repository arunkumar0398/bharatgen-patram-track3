import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from failure_lab import paired, reports, OUT
from pipeline import route_documents


class FailureLabTests(unittest.TestCase):
    def test_shared_omission_without_totals_current_policy_limitation(self):
        row = dict(book_code="B1", title="Science", **{"class": "8"},
                   language="English", edition="2026", qty=10, legibility="clear")
        pages = [dict(document_type=kind, school_code="S", challan_id="C",
                      page_number=1, page_count=1, received_mark=True,
                      line_items=[copy.deepcopy(row)], declared_total=None)
                 for kind in ("dispatch", "receipt")]
        # Both pages omit a second row. Current policy cannot infer the omission.
        self.assertEqual(route_documents(pages)[0], "ACCEPT")

    def test_shared_omission_with_printed_totals_blocks(self):
        row = dict(book_code="B1", title="Science", **{"class": "8"},
                   language="English", edition="2026", qty=10, legibility="clear")
        pages = [dict(document_type=kind, school_code="S", challan_id="C",
                      page_number=1, page_count=1, received_mark=True,
                      line_items=[copy.deepcopy(row)], declared_total=20)
                 for kind in ("dispatch", "receipt")]
        self.assertNotEqual(route_documents(pages)[0], "ACCEPT")

    def test_published_reports(self):
        for name, content in reports().items():
            self.assertEqual((OUT / name).read_text(), content)
        summary = json.loads((OUT / "summary.json").read_text())
        self.assertEqual(sum(summary["transitions"].values()), 60)
        self.assertEqual(summary["mark_diagnostic"]["ignore_mark"]["wrong_accepts"], 2)
        self.assertEqual(summary["mark_diagnostic"]["scenario_substitution"]["correct_accepts"], 23)
        self.assertEqual(summary["mark_diagnostic"]["first_extraction"]["correct_accepts"], 10)
