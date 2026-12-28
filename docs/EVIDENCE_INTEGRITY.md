# V7 evidence integrity (post-capture CPU audit)

This is an additive audit of the V7 GPU capture published at merge
`ed1aa87ba9af35a94142134c9ae4dce3886bcff3`. It does not change the frozen v3
pipeline, V7 protocol or historical results. No model is loaded or queried.

```sh
python -m pip install Pillow==11.3.0 numpy==2.2.6
python src/verify_all_evidence.py
python -m unittest discover -s tests -v
```

The first command after installation is read-only: it checks the published
baseline anchors, existing V6 and V7 verifiers, re-executes the frozen
routing policy against the recorded responses and exact input images, then
independently scores the reconstructed decisions and compares every case
classification and aggregate metric with the published records.
It also compares the derived reports with committed bytes. Run
`python src/verify_all_evidence.py --write-reports` to regenerate only the
derived reports under `results/audit_v7/`.

## Observed replay

- 120/120 method-case decisions matched (59 completed single, one single
  parse failure, 60 completed Structured).
- 225/225 recorded model calls consumed in sequence.
- Raw output parsing, final route, state, reasons and full evidence objects
  matched. The one recorded JSON `null` response reproduces the original
  parse error and ABSTAIN; it is not counted as a completed inference.
- Independent score matches the 20 fields of the published metrics for both
  methods and all 120 case classifications.
- Structured: 0/60 silent errors, 36/36 unsafe blocked, 11/24 correct clean
  accepts. The two utility targets remain missed.

## Boundaries

Recorded call entries contain raw output, image count and time, but not
prompt text, per-call image hashes or backend authentication. Replaying the
sealed code and exact archived case images checks consistency of decisions,
not that each original call saw that exact prompt or pixels. Swapped
indistinguishable replies cannot be detected from the trace alone. The
strong-single model decision is replayed, not independently regenerated.
Hashes anchor the original repository artifacts; they are not signatures,
not an independent attestation of Kaggle activity, and cannot detect an
attacker who rewrites both the baseline and the verifier. The evidence is
synthetic and generator-labelled. Original wall times are retained as
telemetry, not newly measured GPU latency. Reports are post-capture derived
artifacts, not additional prospective tests or a safety guarantee.
