import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rescore_v1 import normalize_answer, normalize_record, parse_response, run
from restore_cord import restore, digest

class ScoringTests(unittest.TestCase):
    def test_flat_nested_and_numeric(self):
        answer = {"school_code":"S","challan_id":"C","line_items":[
            {"book_code":"B","title":"Math","class":"6","language":"English","edition":"2026","qty":" 95 "}]}
        for obj in (answer, {"route":"ACCEPT","answer":answer}):
            row = {"route":"ACCEPT","evidence":{"answer":None},"calls":[{"raw":json.dumps(obj)}]}
            result = normalize_record(row, "single_strong")
            self.assertEqual(result["evidence"]["answer"]["line_items"][0]["qty"],95)
            self.assertIsNone(row["evidence"]["answer"])
    def test_invalid_and_missing(self):
        self.assertIsNone(parse_response("not JSON"))
        self.assertIsNone(normalize_answer({"line_items":[{"qty":True}]}))
        self.assertIsNone(normalize_answer({"school_code":"S","challan_id":"C","line_items":[
            {"book_code":"B","title":"T","class":"1","language":"E","edition":"Y","qty":"9?"}]}))
    def test_fenced(self):
        self.assertEqual(parse_response('```json\n{"route":"ABSTAIN"}\n```')["route"],"ABSTAIN")
    def test_saved_predictions(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            metrics=run(root,Path(d))
            self.assertEqual(metrics["single_original"]["silent_errors"],12)
            self.assertEqual(metrics["single_strong"]["silent_errors"],16)
            self.assertEqual(metrics["verified"]["silent_errors"],0)
            self.assertEqual(metrics["verified"]["accepted"],2)

class RestoreTests(unittest.TestCase):
    def fixture(self, folder, bad=False):
        image=Image.new("RGB",(10,10),"white")
        b=io.BytesIO(); image.save(b,format="PNG")
        labels=b'{"000": 100}'
        (folder/"labels.json").write_bytes(labels)
        spec={"dataset":"test/dataset","revision":"pinned","split":"test",
              "labels_sha256":digest(labels),"entries":[{"id":"000","image":"000.png",
              "sha256":"0"*64 if bad else digest(b.getvalue())}]}
        (folder/"manifest.json").write_text(json.dumps(spec))
        return image
    def test_restore_and_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d); image=self.fixture(f); calls=[]
            def loader(name,**kw):
                calls.append((name,kw)); return [{"image":image}]
            self.assertEqual(restore(f,loader),1)
            self.assertEqual(calls,[("test/dataset",{"revision":"pinned","split":"test"})])
            self.assertEqual(restore(f,lambda *a,**k:self.fail("unexpected download")),0)
    def test_bad_hash_never_written(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d); image=self.fixture(f,True)
            with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                restore(f,lambda *a,**k:[{"image":image}])
            self.assertFalse((f/"000.png").exists())
    def test_existing_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d); self.fixture(f); (f/"000.png").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                restore(f,lambda *a,**k:self.fail("unexpected download"))
    def test_bad_labels(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d); self.fixture(f); (f/"labels.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"labels checksum"):
                restore(f,lambda *a,**k:self.fail("unexpected download"))
    def test_unsafe_name(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d); self.fixture(f); spec=json.loads((f/"manifest.json").read_text())
            spec["entries"][0]["image"]="../outside.png"
            (f/"manifest.json").write_text(json.dumps(spec))
            with self.assertRaisesRegex(ValueError,"Invalid"):
                restore(f,lambda *a,**k:self.fail("unexpected download"))
if __name__=="__main__":
    unittest.main()
