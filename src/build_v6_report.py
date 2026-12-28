"""Build reproducible case-level diagnostics from the pinned v6 evidence."""
import csv
import json
import statistics
from pathlib import Path
from verify_audit import verify_audit
from verify_evidence import ROOT


def build(output):
    evidence = ROOT / "evidence/v6"
    labels_path = ROOT / "references/labels.json"
    audit = verify_audit(evidence, labels_path)
    labels = json.loads(labels_path.read_text())["holdout"]
    raw = json.loads((evidence / "predictions.json").read_text())
    metrics = json.loads((evidence / "metrics.json").read_text())
    output.mkdir(parents=True, exist_ok=True)
    columns = ["method", "case_id", "scenario", "expected", "actual", "state",
               "correct_accept", "silent_error", "calls", "seconds", "reasons"]
    with (output / "cases.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for method, result in audit.items():
            by_id = {x["case_id"]: x for x in raw[method]}
            for case in result["cases"]:
                record = by_id[case["case_id"]]
                writer.writerow(dict(method=method, scenario=labels[case["case_id"]]["scenario"],
                                     **case, silent_error=case["actual"] == "ACCEPT" and not case["correct_accept"],
                                     calls=len(record["calls"]), seconds=round(record["seconds"], 3),
                                     reasons=" | ".join(record.get("reasons", []))))
    with (output / "confusion.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "expected", "ACCEPT", "SEND_FOR_REVIEW", "ABSTAIN"])
        for method, row in audit.items():
            for expected, values in zip(("ACCEPT","SEND_FOR_REVIEW","ABSTAIN"), row["confusion"]):
                w.writerow([method, expected, *values])
    lines = ["# Version 6 evidence card", "", "Source: pinned saved prediction records, independently scored; no fresh inference.", "",
             "| Method | Correct/accepted | Unsafe routes accepted | Model calls | Wall seconds | Median case seconds |",
             "|---|---:|---:|---:|---:|---:|"]
    for method, r in audit.items():
        m = metrics[method]
        accepted = f'{r["correct_accepted"]}/{r["accepted"]}' if r["accepted"] else "N/A (0 accepted)"
        lines.append(f'| {method} | {accepted} | {r["unsafe_accepted"]}/16 | {m["model_calls"]} | {m["seconds"]:.1f} | {statistics.median(x["seconds"] for x in raw[method]):.1f} |')
    lines += ["", "Timing excludes model loading. No monetary cost is inferred.",
              "", "## Case-level findings", "",
              "- HOL-01: Structured abstains with dispatch incomplete page coverage. The saved dispatch page number is a string; this is a diagnostic lead, not proof of causation.",
              "- HOL-19: Structured detects a quantity difference but abstains due to page coverage. Gold route is review. Both single baselines incorrectly accept.",
              "- HOL-20: Structured abstains for missing/unrecognized documents. Both single baselines incorrectly accept.",
              "- Verified accepts none, reviews 6, abstains on 14 and has 3 failed inference cases. Its selective accuracy is undefined.",
              "", "See [cases.csv](cases.csv) for all 80 decisions and [confusion.csv](confusion.csv) for route confusion. Matrix counts include failed-state safe routes; published routing accuracy requires completed inference.",
              "", "## Limitations", "", "The historical normalization was corrected after output inspection. Zero observed errors in 20 synthetic cases does not establish real-world safety. Under iid sampling, the one-sided 95% zero-event upper bound is 13.9% over all 20 cases and 63.2% over the three accepted cases. The sampling assumption is not established. Public receipt totals are a separate task.", ""]
    (output / "README.md").write_text("\n".join(lines))


if __name__ == "__main__":
    build(ROOT / "docs/audit-v6")
