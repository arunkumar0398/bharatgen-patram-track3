"""Replay recorded hosted mark responses; never performs inference or accepts documents."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from .mark_guard import guard

ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "evidence/v8-playground-development/capture.json"
CAPTURE_SHA256 = "0bed687aea6c09f15c86a17fb0eac20eb23454608c91686eeb2bd183273ae96e"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def index(rows):
    out = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key or key in out:
            raise ValueError("Invalid or duplicate case ID")
        out[key] = row
    if not out:
        raise ValueError("Empty case cohort")
    return out

def replay(capture):
    if sha(capture["prompt"].encode()) != capture["provenance"]["prompt_sha256"]:
        raise ValueError("Prompt hash mismatch")
    inputs = index(capture["inputs"])
    responses = index(capture["captures"])
    if set(inputs) != set(responses):
        raise ValueError("Input/response IDs mismatch")
    for row in inputs.values():
        if sha(base64.b64decode(row["crop_png_base64"], validate=True)) != row["crop_sha256"]:
            raise ValueError("Crop hash mismatch")
    # Policy output is assembled before accessing any fixture gold.
    return [dict(id=key, **guard(responses[key]["raw"])) for key in inputs]

def score(rows, gold):
    if set(index(rows)) != set(gold):
        raise ValueError("Gold IDs mismatch")
    if any(v not in ("present", "absent", "unclear") for v in gold.values()):
        raise ValueError("Invalid gold label")
    return {
        "total": len(rows),
        "schema_valid": sum(r["schema_valid"] for r in rows),
        "strict_correct": sum(r["schema_valid"] and r["observed_mark"] == gold[r["id"]] for r in rows),
        "label_only_correct": sum(r["observed_mark"] == gold[r["id"]] for r in rows),
        "false_present": sum(r["observed_mark"] == "present" and gold[r["id"]] != "present" for r in rows),
        "non_present": sum(v != "present" for v in gold.values()),
        "unclear_correct": sum(r["observed_mark"] == "unclear" and gold[r["id"]] == "unclear" for r in rows),
        "unclear_total": sum(v == "unclear" for v in gold.values()),
        "review": sum(r["route"] == "SEND_FOR_REVIEW" for r in rows),
        "document_accepts": sum(r["route"] == "ACCEPT" for r in rows),
    }

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="Optional new output file; existing files are not overwritten")
    args = p.parse_args()
    raw = CAPTURE.read_bytes()
    if sha(raw) != CAPTURE_SHA256:
        raise SystemExit("Capture hash mismatch")
    capture = json.loads(raw)
    rows = replay(capture)
    result = dict(mode="cached_hosted_response_replay_not_fresh_inference",
                  capture_sha256=sha(raw), rows=rows,
                  metrics=score(rows, capture["post_capture_gold"]))
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            f.write(rendered + "\n")
    print(rendered)

if __name__ == "__main__":
    main()
