"""Verify and replay the captured prospective benchmark without GPU, network or mutation."""
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from v7 import run_prospective
from evaluate_v3 import canonical_answer
from rescore_v1 import normalize_record

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/v7"
ARTIFACTS = {"capture_manifest.json", "environment.json", "metrics.json",
             "predictions.json", "inputs.zip", "gold.json", "provenance.json", "cases.csv"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cases(bundle, capture):
    cases, _ = run_prospective.check(bundle)
    gold = json.loads((capture / "gold.json").read_text())
    raw = json.loads((capture / "predictions.json").read_text())
    result = []
    for method in run_prospective.METHODS:
        for source in sorted(raw[method], key=lambda row: row["case_id"]):
            row = normalize_record(source, method)
            cid = row["case_id"]
            label = gold[cid]
            answer = canonical_answer(row.get("evidence", {}).get("answer"))
            accepted = row["route"] == "ACCEPT"
            correct = accepted and label["route"] == "ACCEPT" and answer is not None and answer == canonical_answer(label.get("answer"))
            result.append({"case_id": cid, "layout": cases[cid]["layout_id"],
                           "scenario": label["scenario"], "method": method,
                           "expected_route": label["route"], "actual_route": row["route"],
                           "state": row["state"], "correct_accept": int(correct),
                           "silent_error": int(accepted and not correct),
                           "false_alarm": int(label["route"] == "ACCEPT" and not accepted),
                           "model_calls": len(row["calls"]), "seconds": row["seconds"]})
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(result[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)
    return result, stream.getvalue()


def verify(capture=EVIDENCE):
    manifest = json.loads((capture / "SHA256SUMS.json").read_text())
    if set(manifest) != ARTIFACTS:
        raise ValueError("Unexpected artifact manifest")
    for name, expected in manifest.items():
        if sha(capture / name) != expected:
            raise ValueError("Changed artifact: " + name)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bundle = tmp / "bundle"
        bundle.mkdir()
        with zipfile.ZipFile(capture / "inputs.zip") as archive:
            members = archive.namelist()
            if len(members) != len(set(members)):
                raise ValueError("Duplicate archive member")
            for member in archive.infolist():
                path = Path(member.filename)
                if path.is_absolute() or ".." in path.parts or member.is_dir():
                    raise ValueError("Unsafe or unexpected archive path")
            manifest = json.loads(archive.read("inputs_manifest.json"))
            expected = {"inputs_manifest.json"} | {
                f"inputs/{cid}/{name}" for cid, spec in manifest.items() for name in spec["images"]
            }
            if set(members) != expected:
                raise ValueError("Unexpected or missing archive members")
            archive.extractall(bundle)
        for name in ("predictions.json", "capture_manifest.json"):
            shutil.copyfile(capture / name, tmp / name)
        run_prospective.score(bundle, capture / "gold.json", tmp)
        actual = json.loads((tmp / "metrics.json").read_text())
        expected = json.loads((capture / "metrics.json").read_text())
        if actual != expected:
            raise ValueError("Published metrics differ from replay")
        rows, csv_data = load_cases(bundle, capture)
        if csv_data.encode() != (capture / "cases.csv").read_bytes():
            raise ValueError("Case report differs from replay")
        for method in run_prospective.METHODS:
            group = [r for r in rows if r["method"] == method]
            metrics = actual[method]
            if len(group) != 60 or sum(r["silent_error"] for r in group) != metrics["silent_errors"]:
                raise ValueError("Case-level safety counts differ")
            if sum(r["correct_accept"] for r in group) != metrics["accepted"] - metrics["silent_errors"]:
                raise ValueError("Case-level correct acceptance counts differ")
    print("V7 evidence verified: sealed inputs, gold, raw predictions, metrics and 120 case decisions.")
    return actual


if __name__ == "__main__":
    verify()
