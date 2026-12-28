"""Check raw-to-normalized linkage and independent scores against v6 metrics."""
import json
import math
from pathlib import Path

from audit_v6 import audit_decisions
from rescore_v1 import normalize_record
from verify_evidence import ROOT, verify_evidence


def verify_audit(directory, labels_path):
    verify_evidence(directory)
    raw = json.loads((directory / "predictions.json").read_text())
    normalized = json.loads((directory / "normalized_answers.json").read_text())
    if set(raw) != set(normalized):
        raise ValueError("Method mismatch")
    for method, rows in raw.items():
        derived = []
        for record in rows:
            row = normalize_record(record, method)
            derived.append({"case_id": row["case_id"], "route": row["route"],
                            "state": row["state"], "answer": row.get("evidence", {}).get("answer")})
        if derived != normalized[method]:
            raise ValueError("Raw and normalized answers disagree: " + method)
    labels = json.loads(labels_path.read_text())["holdout"]
    audit = audit_decisions(normalized, labels)
    published = json.loads((directory / "metrics.json").read_text())
    if set(audit) != set(published):
        raise ValueError("Metric method mismatch")
    for method, row in audit.items():
        for key in ("total", "accepted", "silent_errors", "routing_accuracy",
                    "accuracy_on_accepted", "failed"):
            actual, expected = row[key], published[method][key]
            if actual is None or expected is None:
                match = actual is expected
            else:
                match = math.isclose(actual, expected, rel_tol=0, abs_tol=1e-9)
            if not match:
                raise ValueError(f"Metric mismatch: {method}.{key}: {actual} != {expected}")
    return audit


if __name__ == "__main__":
    verify_audit(ROOT / "evidence/v6", ROOT / "references/labels.json")
    print("Raw linkage and independent scores match all four published methods.")
