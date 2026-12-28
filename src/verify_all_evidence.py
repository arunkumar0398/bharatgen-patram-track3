"""Verify original evidence, replay V7 raw calls, independently score, and check reports."""
import argparse
import csv
import io
import json
from pathlib import Path
import tempfile
import zipfile

from audit_v7 import audit, ROUTES
from replay_v7_calls import replay_predictions
from verify_v7 import EVIDENCE, ROOT, sha, verify
from v7.run_prospective import check
from verify_evidence import verify_evidence
from verify_audit import verify_audit as verify_v6_audit

OUTPUT = ROOT / "results/audit_v7"
# Anchors to the already-published PR #3 merge, not a signature or independent custody.
ANCHORS = {
    "evidence/v6/SHA256SUMS.json": "f6683af5173e1521bf874d1ae5e1e8cf36ba65a1f2fb1cb3db5b38820d937446",
    "evidence/v6/Patram_CORD_Metrics_v6.csv": "17113cbc9140ff3f4bda7574e30afe13e9b0b3d55537b256cfda1acaab62e85f",
    "evidence/v6/Patram_Track3_Metrics_v6.csv": "31d8cf61ed9380ccbcfbb8e69e516fdfd93fb64eaed3a8f67aab7f18f02bee30",
    "evidence/v6/cord_metrics.json": "af06553b972287870bc42f59a5fb420447fa8f9b4afe7bc4915c709b18a50200",
    "evidence/v6/cord_predictions.json": "c4d21ca5d7b59055e61d3985dc3850fd1cf010b851a56632396f07a272978a32",
    "evidence/v6/environment.json": "7a4f321162fd509e3e9f8407b6051a422d1533c45f216083b32331b12663a741",
    "evidence/v6/metrics.json": "d47345d6a2f48d533639aa4d98e536c2847c209f0bde67e03efa89db1e1377c9",
    "evidence/v6/normalized_answers.json": "b0366b455bd6949760a553418b40d79bf6a2eefb1fb6db53ec97c57614bd3850",
    "evidence/v6/predictions.json": "22dbfdb4b8e827612e6bb7ce113b3a1ad396f4eca5333fc3b15dbb07f97d7f8f",
    "evidence/v6/provenance.json": "91cd7a5dbdb14013f866d89a77cf81148a2d6e85ffd613cf68a0e130a1ab94a3",
    "evidence/v7/SHA256SUMS.json": "c7f15988c4e6ffb3ebebdb8e991b0469f91ac5724f67ab122b4df10b3aa22d7e",
    "protocols/v7_seal.json": "c38f898426fe8cab87a4ded66aa1258351ebdb0f1b2d4e9d154931197fc2c08f",
}


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def build_reports():
    for name, digest in ANCHORS.items():
        if sha(ROOT / name) != digest:
            raise ValueError("Published baseline anchor changed: " + name)
    verify_evidence(ROOT / "evidence/v6")
    verify_v6_audit(ROOT / "evidence/v6", ROOT / "references/labels.json")
    published = verify()
    # Earlier verify() validates archive membership and all hashes. Read exact approved names only.
    with tempfile.TemporaryDirectory() as d:
        bundle = Path(d)
        with zipfile.ZipFile(EVIDENCE / "inputs.zip") as archive:
            manifest = json.loads(archive.read("inputs_manifest.json"))
            (bundle / "inputs_manifest.json").write_bytes(archive.read("inputs_manifest.json"))
            for cid, spec in manifest.items():
                for name in spec["images"]:
                    p = bundle / "inputs" / cid / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(archive.read(f"inputs/{cid}/{name}"))
        cases, _ = check(bundle)
        predictions = json.loads((EVIDENCE / "predictions.json").read_text())
        reconstructed = replay_predictions(bundle, cases, predictions)
    # The standalone replay function has no gold parameter.
    gold = json.loads((EVIDENCE / "gold.json").read_text())
    metrics, rows, matrices = audit(reconstructed, {cid: gold[cid] for cid in cases})
    if metrics != published:
        raise ValueError("Independent metrics mismatch")
    for row in rows:
        row["layout"] = cases[row["case_id"]]["layout_id"]
        row["scenario"] = gold[row["case_id"]]["scenario"]
    # Check each independent classification against the existing case ledger, not just totals.
    with (EVIDENCE / "cases.csv").open(newline="") as f:
        ledger = {(r["method"], r["case_id"]): r for r in csv.DictReader(f)}
    if len(ledger) != len(rows):
        raise ValueError("Case audit count mismatch")
    for row in rows:
        if any(str(value) != ledger[(row["method"], row["case_id"])][key] for key, value in row.items()):
            raise ValueError("Independent case audit mismatch")
    confusion = [{"method": method, "expected_route": expected, "actual_route": actual,
                  "count": matrix[i][j]} for method, matrix in matrices.items()
                 for i, expected in enumerate(ROUTES) for j, actual in enumerate(ROUTES)]
    replay = {"baseline_commit": "ed1aa87ba9af35a94142134c9ae4dce3886bcff3",
              "scope": "recorded-response replay; not fresh model inference or authenticated capture",
              "records_matched": len(rows), "completed_records_matched": sum(v["completed"] for v in metrics.values()),
              "error_records_matched": sum(v["failed"] for v in metrics.values()),
              "recorded_calls_consumed": sum(v["model_calls"] for v in metrics.values()),
              "compared": ["route", "state", "reasons", "evidence", "calls"],
              "independent_metrics_match": True, "independent_case_ledger_match": True,
              "limitations": ["prompt text and per-call pixel hash were not recorded",
                              "timings are preserved telemetry, not rerun",
                              "checksums are not signatures; labels are generator-authored"]}
    return {"replay_report.json": json_bytes(replay), "independent_metrics.json": json_bytes(metrics),
            "case_audit.csv": csv_bytes(rows), "confusion_matrix.csv": csv_bytes(confusion)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-reports", action="store_true", help="Write derived reports only")
    args = p.parse_args()
    reports = build_reports()
    if args.write_reports:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for name, data in reports.items():
            (OUTPUT / name).write_bytes(data)
    else:
        for name, data in reports.items():
            if (OUTPUT / name).read_bytes() != data:
                raise ValueError("Derived report mismatch: " + name)
    print("PASS: 120 reconstructed decisions, 225 recorded calls, independent V7 metrics and case ledger.")


if __name__ == "__main__":
    main()
