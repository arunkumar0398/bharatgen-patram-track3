"""Independent scoring of normalized saved decisions. No model inference."""
import argparse
import json
from pathlib import Path

METHODS = {"single_original", "single_strong", "structured", "verified"}
ROUTES = ("ACCEPT", "SEND_FOR_REVIEW", "ABSTAIN")


def answer_key(answer):
    if not isinstance(answer, dict):
        return None
    def text(value):
        return " ".join(str(value).split()).casefold() if value is not None else ""
    ids = tuple(text(answer.get(k)) for k in ("school_code", "challan_id"))
    items = answer.get("line_items")
    if not all(ids) or not isinstance(items, list) or not items:
        return None
    rows = []
    for item in items:
        if not isinstance(item, dict) or type(item.get("qty")) is not int:
            return None
        fields = tuple(text(item.get(k)) for k in
                       ("book_code", "title", "class", "language", "edition"))
        if not all(fields):
            return None
        rows.append((fields, item["qty"]))
    return ids, sorted(rows)


def audit_decisions(predictions, labels):
    if set(predictions) != METHODS:
        raise ValueError("Expected four methods")
    result = {}
    for method, records in predictions.items():
        ids = [r["case_id"] for r in records]
        if len(ids) != len(set(ids)) or set(ids) != set(labels):
            raise ValueError("Invalid case IDs: " + method)
        matrix = [[0] * 3 for _ in ROUTES]
        accepted = correct = unsafe_accepted = clean_correct = route_correct = failed = 0
        cases = []
        for record in records:
            label = labels[record["case_id"]]
            expected, actual = label["route"], record["route"]
            if expected not in ROUTES or actual not in ROUTES:
                raise ValueError("Invalid route")
            complete = record["state"] == "complete"
            if not complete and actual == "ACCEPT":
                raise ValueError("Failed inference accepted")
            matrix[ROUTES.index(expected)][ROUTES.index(actual)] += 1
            route_correct += complete and expected == actual
            failed += not complete
            accepted += actual == "ACCEPT"
            key = answer_key(record.get("answer"))
            right = actual == "ACCEPT" and expected == "ACCEPT" and key is not None and key == answer_key(label.get("answer"))
            correct += right
            unsafe_accepted += actual == "ACCEPT" and expected != "ACCEPT"
            cases.append({"case_id": record["case_id"], "expected": expected,
                          "actual": actual, "correct_accept": bool(right), "state": record["state"]})
        result[method] = {"total": len(labels), "accepted": accepted,
                          "correct_accepted": correct, "silent_errors": accepted - correct,
                          "unsafe_accepted": unsafe_accepted, "failed": failed,
                          "routing_accuracy": route_correct / len(labels) if labels else None,
                          "accuracy_on_accepted": correct / accepted if accepted else None,
                          "confusion": matrix, "cases": cases}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--predictions", type=Path, required=True)
    p.add_argument("--labels", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = audit_decisions(json.loads(args.predictions.read_text()),
                             json.loads(args.labels.read_text())["holdout"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for method, row in result.items():
        print(method, row["accepted"], row["silent_errors"], row["routing_accuracy"])


if __name__ == "__main__":
    main()
