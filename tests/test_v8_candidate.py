import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from v8.candidate import run_case, CHECK
from pipeline import EXTRACT


class FakeBackend:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
    def ask(self, images, prompt, limit):
        self.calls.append(dict(images=len(images), prompt=prompt))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return copy.deepcopy(response)


def fixture():
    row = dict(book_code="B", title="Science", **{"class":"8"}, language="English",
               edition="2026", qty=10, legibility="clear")
    pages = [dict(document_type=kind, school_code="S", challan_id="C", page_number=1,
                  page_count=1, received_mark=True, line_items=[copy.deepcopy(row)],
                  declared_total=10) for kind in ("dispatch", "receipt")]
    checks = dict(pages=[dict(image_index=i, document_type=p["document_type"], row_count=1,
                             printed_total=10, table_complete=True,
                             mark="not_applicable" if i==1 else "present")
                         for i,p in enumerate(pages,1)])
    return pages + [checks]


class V8CandidateTests(unittest.TestCase):
    def run_fixture(self, fixture, images=("a","b")):
        return run_case(FakeBackend(fixture), list(images))

    def test_positive_and_blind_calls(self):
        result = self.run_fixture(fixture())
        self.assertEqual(result["route"], "ACCEPT")
        self.assertEqual([c["images"] for c in result["calls"]], [1,1,2])
        self.assertEqual([c["prompt"] for c in result["calls"]], [EXTRACT,EXTRACT,CHECK])
        self.assertEqual(result["evidence"]["answer"]["school_code"], "S")

    def test_missing_page_abstains_no_calls(self):
        result = self.run_fixture([], ("a",))
        self.assertEqual(result["route"], "ABSTAIN")
        self.assertEqual(result["calls"], [])

    def test_shared_omission_count(self):
        f = fixture()
        for check in f[2]["pages"]:
            check["row_count"] = 2
        self.assertEqual(self.run_fixture(f)["route"], "ABSTAIN")

    def test_shared_omission_missing_totals(self):
        f = fixture()
        for page in f[:2]:
            page["declared_total"] = None
        for check in f[2]["pages"]:
            check["printed_total"] = None
        self.assertEqual(self.run_fixture(f)["route"], "ABSTAIN")

    def test_independent_mark_disagreement(self):
        f = fixture()
        f[2]["pages"][1]["mark"] = "absent"
        self.assertEqual(self.run_fixture(f)["route"], "ABSTAIN")

    def test_confirmed_absent_mark_review(self):
        f = fixture()
        f[1]["received_mark"] = False
        f[2]["pages"][1]["mark"] = "absent"
        self.assertEqual(self.run_fixture(f)["route"], "SEND_FOR_REVIEW")

    def test_confirmed_quantity_mismatch(self):
        f = fixture()
        f[1]["line_items"][0]["qty"] = 9
        f[1]["declared_total"] = 9
        f[2]["pages"][1]["printed_total"] = 9
        self.assertEqual(self.run_fixture(f)["route"], "SEND_FOR_REVIEW")

    def test_unreadable_or_malformed_evidence_never_approves(self):
        for key, value in (("row_count", True), ("table_complete", "true"),
                           ("printed_total", None), ("image_index", 1),
                           ("document_type", "dispatch"), ("mark", "unclear")):
            with self.subTest(key=key):
                f = fixture()
                f[2]["pages"][1][key] = value
                result = self.run_fixture(f)
                self.assertEqual(result["route"], "ABSTAIN")
                self.assertNotIn("answer", result["evidence"])

    def test_invalid_check_fails_closed(self):
        for check in ({}, {"pages":[]}, {"pages":[None,None]}, ValueError("invalid JSON")):
            with self.subTest(check=check):
                f = fixture()
                f[2] = check
                result = self.run_fixture(f)
                self.assertEqual(result["route"], "ABSTAIN")

    def test_correlated_wrong_reads_remain_possible(self):
        # A fabricated matching pair is indistinguishable from a true one if both
        # call stages omit the same row and both misread the printed total.
        f = fixture()
        # The hidden truth is deliberately not passed to the router.
        hidden_document_rows = f[0]["line_items"] + [dict(book_code="SECOND", qty=7)]
        result = self.run_fixture(f)
        self.assertEqual(result["route"], "ACCEPT")
        self.assertLess(len(result["evidence"]["answer"]["line_items"]), len(hidden_document_rows))


if __name__ == "__main__":
    unittest.main()
