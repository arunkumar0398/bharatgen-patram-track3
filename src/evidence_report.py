"""Summarize independently scored saved decisions; intervals assume iid cases."""
import argparse
import json
from pathlib import Path


def zero_error_upper(n, alpha=0.05):
    if type(n) is not int or n < 0 or not 0 < alpha < 1:
        raise ValueError("Invalid sample size or alpha")
    return 1 - alpha ** (1 / n) if n else None


def summarize(audit):
    result = {}
    for method, row in audit.items():
        clean = sum(c["expected"] == "ACCEPT" for c in row["cases"])
        result[method] = {k: row[k] for k in
                          ("total", "accepted", "correct_accepted", "silent_errors", "unsafe_accepted", "failed", "confusion")}
        result[method].update(clean_cases=clean,
                              clean_recall=row["correct_accepted"] / clean if clean else None,
                              coverage=row["accepted"] / row["total"] if row["total"] else None,
                              zero_error_upper95=zero_error_upper(row["total"]) if row["silent_errors"] == 0 else None)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audit", type=Path)
    args = p.parse_args()
    print(json.dumps(summarize(json.loads(args.audit.read_text())), indent=2))
