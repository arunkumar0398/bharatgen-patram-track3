# V8 independent evidence candidate — experimental

**Status:** Isolated research prototype, not the submission operating point. CPU policy tests and recorded hosted mark replay only. The paired candidate has no successful prospective validation. V7 Structured remains the default; no runtime or frozen-evidence change is made to V6/V7.

## Motivation

V7 Structured blocked all 32 wrong baseline approvals on 60 synthetic pairs,
but accepted only 11 of 24 clean pairs. Post-hoc mark substitution showed that
ignoring receipt marks would approve two unsafe pairs. Another known limitation
is shared table omissions. Neither diagnostic justifies relaxing the router on
the exposed V7 sample.

## Candidate contract

For a two-image single-page pair, read each image separately using the existing
extraction prompt, then make one additional blind multi-image call. The third
call sees neither extracted answers nor the first call's route; it returns
physical table row counts, printed totals, completeness, document kind and
receipt mark status. The deterministic router requires explicit agreement,
checks quantities and identifiers, and defers when any added evidence is
missing or contradictory. A confirmed absent mark or a legible reconciliation
mismatch with otherwise complete evidence routes to review.

- No template-specific seal color or position.
- Three model calls per supported pair; unsupported image counts abstain without
  inference. Multi-page documents are not supported by this candidate.
- Missing printed totals abstain: intentional conservative scope restriction.
- The same VLM makes both reads; this is independent prompting, not statistical
  independence, and correlated omissions remain possible.
- Model-generated mark status is not proof of a genuine signature. The policy
  checks visibility, not identity, authenticity or legal validity.

Single-case capture (requires the existing pinned Patram model and CUDA):

```bash
python src/v8/candidate.py --model-dir /path/to/patram --output /new/candidate.json dispatch.png receipt.png
python -m unittest discover -s tests -p test_v8_candidate.py -v
```

The capture includes raw responses, route, reasons, image hashes, candidate and
manifest hashes, device name, and elapsed time. It is not a sealed evaluation
runner: it does not itself verify model file hashes or score against gold.

## Release gate — proposed, not yet executed

1. Collect a fresh calibration set (12 clean, 12 unsafe), including varied mark
   placements, absent/unclear marks, missing totals, duplicate and omitted
   rows, same-total item substitutions, and adversarial document text.
   Diagnose false disagreement and model correlation. Do not reuse V7 labels
   for a new prospective score.
2. Freeze prompt, policy, grader, exact model revision, calibration metadata,
   input images and a new group-disjoint prospective manifest. Keep prospective
   gold outside the inference environment until predictions are sealed.
3. Compare V7 Structured and V8 on the same fresh prospectively frozen inputs.
   Recommended target: >=24 clean and >=60 unsafe cases, with no group leakage.
   This sample is a proposal, not an existing benchmark.
4. Proposed promotion criteria: zero observed unsafe approvals AND zero wrong
   clean approvals, clean-case correct acceptance >=75% and higher than the
   matched V7 baseline, <=3.5 mean model calls per case, complete raw capture
   and independently replayable scoring. Report paired differences, routes,
   failures, scope coverage and confidence intervals. Zero observed errors
   is not proof of zero population risk.
5. Hold promotion if any criterion fails or is not measured. Commit fresh
   evidence under a new version only. Preserve V7 as the currently validated
   baseline. A short calibration run cannot clear the prospective gate.

## Deadline completion: research-only merge scope

The repository owner requested completion of PR #7 as an experimental component.
This is not owner approval of V8's proposed promotion criteria or an independent
validation of model accuracy. The prospective gate above remains NO-GO.

The separate mark-response boundary guard checks the exact object contract without
repairing scalars or accepting documents. It does not integrate into the paired
candidate (the contracts differ). Its executable replay verifies capture, prompt,
crop and case identity before scoring against fixture gold. The observed 8/8
reviews, 0/8 strict correct, 6/8 scalar-label correct, 0/5 false present and 0/2
unclear recall are containment/diagnostics, not a clean-case utility gain.

```bash
PYTHONPATH=src python -m v8.replay_playground
python -m unittest discover -s tests -p 'test_v8*.py' -v
```

The pinned [Kaggle crop pilot](https://www.kaggle.com/code/rudra4shiva/patram-receipt-mark-development-pilot/log?scriptVersionId=389498039)
was still queued with 0 B output after 41 minutes on 28 December. The CPU
replay is an alternative for reproducible investigation, not a substitute for
fresh pinned inference. Do not report V8 as a validated benchmark result.
