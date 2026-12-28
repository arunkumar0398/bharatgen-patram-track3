from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import json
import unittest
from v8.mark_guard import guard

class GuardTests(unittest.TestCase):
    def test_valid_present_only_candidate(self):
        self.assertEqual(guard('{"mark":"present"}'),dict(schema_valid=True,observed_mark='present',route='CANDIDATE_PRESENT',reason='MARK_ONLY_NOT_DOCUMENT_ACCEPTANCE'))
    def test_absent_requires_review(self):
        self.assertEqual(guard('{"mark":"absent"}'),dict(schema_valid=True,observed_mark='absent',route='SEND_FOR_REVIEW',reason='ABSENCE_NOT_VERIFIED'))
    def test_unclear_requires_review(self):
        self.assertEqual(guard('{"mark":"unclear"}'),dict(schema_valid=True,observed_mark='unclear',route='SEND_FOR_REVIEW',reason='AMBIGUOUS_MARK'))
    def test_scalar_diagnostic_never_promoted(self):
        for x in ('present','absent','unclear'):
            with self.subTest(x=x):
                self.assertEqual(guard(json.dumps(x)),dict(schema_valid=False,observed_mark=x,route='SEND_FOR_REVIEW',reason='SCHEMA_INVALID'))
    def test_malformed_and_extra_fields_fail_closed(self):
        for raw in ('', 'present','{"mark":','```json\n{"mark":"present"}\n```','{"mark":"present"} ACCEPT','{"mark":"present","route":"ACCEPT"}', '{}','{"mark":true}','{"mark":null}','{"mark":["present"]}','{"mark":"PRESENT"}','{"mark":"present "}','["present"]','{"mark":"present","mark":"absent"}','{"mark":"present","mark":"present"}','{"mark":NaN}', None, b'{"mark":"present"}'):
            with self.subTest(raw=raw):
                self.assertEqual(guard(raw),dict(schema_valid=False,observed_mark=None,route='SEND_FOR_REVIEW',reason='SCHEMA_INVALID'))
    def test_whitespace_around_valid_object(self):
        self.assertEqual(guard(' \n{"mark":"present"}\t')['route'],'CANDIDATE_PRESENT')
    def test_excessively_large_and_deep_input_fails_closed(self):
        for raw in (' '*10000+'{"mark":"present"}', '['*1500+'0'+']'*1500):
            with self.subTest(length=len(raw)):
                self.assertEqual(guard(raw)['route'],'SEND_FOR_REVIEW')
    def test_no_document_accept_route(self):
        for mark in ('present','absent','unclear'):
            self.assertNotEqual(guard(json.dumps({'mark':mark}))['route'],'ACCEPT')

if __name__=='__main__': unittest.main()
