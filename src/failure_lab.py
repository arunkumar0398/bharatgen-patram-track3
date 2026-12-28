"""Exploratory analysis of frozen V7 outputs. No new inference."""
import csv
import io
import json
from pathlib import Path
from audit_v7 import accepted_answer, answer_key

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/failure_lab"


def paired(predictions, gold):
    methods = ("single_strong", "structured")
    indexed = []
    for method in methods:
        rows = predictions[method]
        by_id = {r["case_id"]: r for r in rows}
        if len(by_id) != len(rows) or set(by_id) != set(gold):
            raise ValueError("Case membership mismatch")
        indexed.append(by_id)
    result = []
    for cid in sorted(gold):
        label = gold[cid]
        target = answer_key(label.get("answer"))
        states = []
        for method, lookup in zip(methods, indexed):
            row = lookup[cid]
            if row["state"] != "complete":
                states.append("failed")
            elif row["route"] != "ACCEPT":
                states.append(row["route"])
            else:
                answer = accepted_answer(row, method)
                states.append("correct_accept" if label["route"] == "ACCEPT" and answer is not None and answer == target else "wrong_accept")
        result.append(dict(case_id=cid, scenario=label["scenario"],
                           expected=label["route"], baseline=states[0], structured=states[1]))
    return result


def csv_text(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def reports():
    from verify_v7 import verify
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        verify()
    root = ROOT / "evidence/v7"
    pred = json.loads((root / "predictions.json").read_text())
    gold = json.loads((root / "gold.json").read_text())
    ids = {r["case_id"] for r in pred["structured"]}
    rows = paired(pred, {cid: gold[cid] for cid in ids})
    counts = {}
    for r in rows:
        key = r["baseline"] + " -> " + r["structured"]
        counts[key] = counts.get(key, 0) + 1
    baseline_accepts = sum(r["baseline"] in ("correct_accept", "wrong_accept") for r in rows)
    baseline_wrong = sum(r["baseline"] == "wrong_accept" for r in rows)
    matched = sum(r["structured"] == "correct_accept" for r in rows)
    summary = dict(scope="Post-hoc V7 paired analysis of saved decisions",
                   cases=len(rows), transitions=counts,
                   random_subset_reference=dict(accepted=matched, expected_wrong=matched*baseline_wrong/baseline_accepts if baseline_accepts else None,
                   assumption="Uniform sampling without replacement from 56 baseline accepts"))
    return {"paired.csv": csv_text(rows), "summary.json": json.dumps(summary, indent=2, sort_keys=True)+"\n"}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name, content in reports().items():
        if args.write:
            OUT.mkdir(parents=True, exist_ok=True)
            (OUT / name).write_text(content)
        elif (OUT / name).read_text() != content:
            raise ValueError("Report mismatch: " + name)
    print("Paired evidence verified")
