"""Normalize and score saved predictions without rerunning inference."""
import argparse
import json
from pathlib import Path

from evaluate_v3 import score
from rescore_v1 import normalize_record

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"single_original", "single_strong", "structured", "verified"}


def rescore(predictions, labels_path, output):
    original = json.loads(predictions.read_text())
    labels = json.loads(labels_path.read_text())["holdout"]
    if set(original) != METHODS:
        raise ValueError("Expected all four evaluation methods")
    normalized = {}
    for method, rows in original.items():
        ids = [row["case_id"] for row in rows]
        if len(ids) != len(set(ids)) or set(ids) != set(labels):
            raise ValueError(f"Incomplete or duplicate case IDs: {method}")
        normalized[method] = [normalize_record(row, method) for row in rows]
    metrics = {method: score(rows, labels) for method, rows in normalized.items()}
    output.mkdir(parents=True, exist_ok=True)
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    answers = {
        method: [{"case_id": r["case_id"], "route": r["route"], "state": r["state"],
                  "answer": r.get("evidence", {}).get("answer")} for r in rows]
        for method, rows in normalized.items()
    }
    (output / "normalized_answers.json").write_text(json.dumps(answers, indent=2) + "\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--labels", type=Path, default=ROOT / "references/labels.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(rescore(args.predictions, args.labels, args.output), indent=2))
