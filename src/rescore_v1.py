"""Post-evaluation rescore of saved responses. Never runs inference or edits frozen files."""
import argparse
import copy
import csv
import json
import re
from pathlib import Path
from evaluate_v3 import score, canonical_answer

ROOT = Path(__file__).resolve().parents[1]

def normalize_answer(answer):
    """Normalize only decimal integer quantity strings; retain all other evidence."""
    if not isinstance(answer, dict) or not isinstance(answer.get("line_items"), list):
        return None
    answer = copy.deepcopy(answer)
    for row in answer["line_items"]:
        if not isinstance(row, dict):
            return None
        qty = row.get("qty")
        if isinstance(qty, str) and re.fullmatch(r"[0-9]+", qty.strip()):
            row["qty"] = int(qty.strip())
    return answer if canonical_answer(answer) is not None else None

def parse_response(raw):
    if not isinstance(raw, str):
        return None
    raw = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw.strip(), flags=re.I)
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return obj if isinstance(obj, dict) else None

def normalize_record(record, method):
    row = copy.deepcopy(record)
    evidence = row.setdefault("evidence", {})
    answer = evidence.get("answer")
    if row["route"] == "ACCEPT" and method in ("single_original", "single_strong"):
        calls = row.get("calls", [])
        obj = parse_response(calls[0].get("raw")) if calls else None
        if answer is None and obj:
            answer = obj.get("answer")
            if answer is None and "line_items" in obj:
                answer = obj
    if row["route"] == "ACCEPT":
        evidence["answer"] = normalize_answer(answer)
    return row

def run(root=ROOT, output=None):
    source = root / "results/holdout_v3"
    output = output or root / "results/rescored_v1"
    output.mkdir(parents=True, exist_ok=True)
    original = json.loads((source / "predictions.json").read_text())
    labels = json.loads((root / "references/labels.json").read_text())["holdout"]
    normalized = {}
    for method, rows in original.items():
        ids = [r["case_id"] for r in rows]
        if len(ids) != len(set(ids)) or set(ids) != set(labels):
            raise ValueError(f"Incomplete or duplicate case IDs: {method}")
        normalized[method] = [normalize_record(r, method) for r in rows]
    metrics = {method: score(rows, labels) for method, rows in normalized.items()}
    # Do not duplicate raw model calls in this derived artifact.
    details = {m: [{"case_id": r["case_id"], "route": r["route"], "state": r["state"],
                    "answer": r.get("evidence", {}).get("answer")} for r in rows]
               for m, rows in normalized.items()}
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (output / "normalized_answers.json").write_text(json.dumps(details, indent=2) + "\n")
    fields = ["method", "total", "completed", "failed", "accepted", "coverage",
              "accuracy_on_accepted", "silent_errors", "silent_error_rate",
              "unsafe_accept_rate", "reviewed", "abstained", "routing_accuracy"]
    with (output / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for method, values in metrics.items():
            writer.writerow({"method": method, **values})
    (output / "CORRECTION.md").write_text(
        "# Post-evaluation rescoring\n\n"
        "Original predictions and metrics remain in results/holdout_v3. "
        "The original scorer discarded flat single-step answers and required integer quantities. "
        "This rescoring accepts equivalent flat or nested answers and decimal integer strings "
        "for every method. Routes and failures are unchanged. No inference was rerun. "
        "Silent errors count accepted answers with an incorrect route or answer, divided by all cases.\n")
    return metrics

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(output=args.output), indent=2))
