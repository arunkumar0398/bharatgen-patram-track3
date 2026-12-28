# V8 Playground receipt-mark findings — 28 December 2026

**Disposition: NO-GO for V8 promotion; V7 remains the validated operating point.** This closes the receipt-mark development investigation for the deadline, not the prospective release gate. No candidate routing, historical evidence, or submission packaging has been changed.

## Observations

- Earlier V8 Kaggle calibration (version 389426607): 24/24 ABSTAIN, 21/24 receipt-mark flags, 22/22 second-image independent checks reported absent. These are browser-observed counts, not a locally checksum-verified original artifact or independent accuracy score.
- Separate 8-case synthetic development test: exact crop inputs, unchanged prompt, separate conversations, 8 completed calls, 160 Playground credits used (10000 → 9840). Gold was not supplied to inference. The hosted serving revision/configuration is unknown.
- All eight responses were JSON strings, not the requested object. Strict interface accuracy 0/8; all are invalid.
- Post-hoc scalar-label diagnostic: 6/8 correct; present 3/3, absent 3/3, unclear 0/2. Both ambiguous examples were called absent. False-present 0/5 non-present cases; this small synthetic denominator does not establish population safety.
- Offline guard replay: 8/8 sent for review, 0 document accepts, including all 3 actual present marks. This contains schema failures, not improved recognition or clean-case acceptance. Twelve standalone guard/replay tests and 18 existing local package tests passed; the guard is not integrated into the candidate.
- Pinned Kaggle receipt-mark pilot version 389498039 was still queued (0 B, 31 minutes since notebook submission) at review. Not a completed result.

| Actual / scalar diagnostic | Present | Absent | Unclear |
|---|---:|---:|---:|
| Present | 3 | 0 | 0 |
| Absent | 0 | 3 | 0 |
| Unclear | 0 | 2 | 0 |

## Evidence and replay

[Redacted capture](../evidence/v8-playground-development/capture.json) embeds the eight exact synthetic crop PNGs, SHA-256 values, raw UI-transcribed response strings, observation timestamps, exact prompt, post-capture fixture gold and metrics. Its SHA-256 at creation is `0bed687aea6c09f15c86a17fb0eac20eb23454608c91686eeb2bd183273ae96e`. Private conversation links and DOM snapshots were withheld from the public repo; complete owner-accessible archive SHA-256: `558bb99ba3dbfa543c8a05a99cfedc1e5fcb6f8a2d2491bb206374bd977344ae`. First two cases lacked archived DOM snapshots. This is a UI capture rather than raw API export. Fixture gold was generated from the fixture specification with visual inspection, not independently human annotated.

Run from repository root using Python standard library:

```bash
python - <<'PY'
import base64, hashlib, json
from pathlib import Path
d = json.loads(Path("evidence/v8-playground-development/capture.json").read_text())
assert hashlib.sha256(d["prompt"].encode()).hexdigest() == d["provenance"]["prompt_sha256"]
inputs = {r["id"]: r for r in d["inputs"]}
raw = {r["id"]: r["raw"] for r in d["captures"]}
gold = d["post_capture_gold"]
assert len(inputs) == len(raw) == len(gold) == 8
assert set(inputs) == set(raw) == set(gold)
for row in inputs.values():
    assert hashlib.sha256(base64.b64decode(row["crop_png_base64"], validate=True)).hexdigest() == row["crop_sha256"]
labels = {k: json.loads(v) for k, v in raw.items()}
assert all(isinstance(v, str) and v in {"present", "absent", "unclear"} for v in labels.values())
print("strict schema-valid / total:", sum(isinstance(v, dict) for v in labels.values()), 8)
print("label-only correct / total:", sum(labels[k] == gold[k] for k in gold), 8)
print("false-present / non-present:", sum(labels[k] == "present" and gold[k] != "present" for k in gold), sum(v != "present" for v in gold.values()))
print("unclear recall:", sum(labels[k] == "unclear" and gold[k] == "unclear" for k in gold), sum(v == "unclear" for v in gold.values()))
PY
```

## Gate review

| Proposed release gate | Disposition |
|---|---|
| Fresh calibration | V8 all abstained; crop pilot is diagnostic only |
| Frozen group-disjoint prospective inputs, labels isolated until capture | Not performed for V8 |
| Zero observed unsafe and wrong-clean approvals on matched prospective sample | Not measured |
| Clean-case correct acceptance ≥75% AND better than matched V7 | Not measured; offline guard defers every case |
| Mean calls ≤3.5 and full replayable pinned raw evidence | Candidate design is three calls; prospective result not measured |
| Owner/evaluator approval and independent review | Not obtained |

The Playground crop pilot is not the paired V8 candidate and must not be counted as a V8 benchmark or substitute for the pinned model run. Keep the candidate experimental. The deadline-safe recommendation is V7, with this negative result reported transparently. No additional inference or promotion is authorized solely by this diagnostic.

Next: obtain the queued pinned pilot if it finishes, compare like-for-like crop predictions, and use fresh group-disjoint prospective cases after any revised contract is approved. Do not tune on exposed holdout labels and do not equate no approvals with useful correctness.
