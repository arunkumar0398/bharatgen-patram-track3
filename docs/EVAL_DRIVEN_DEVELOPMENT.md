# Eval-driven development methodology

This document describes the existing Patram 1.5 textbook dispatch/receipt workflow and its evaluation evidence. It does not assert production deployment, an official EDD certification, or a new GPU run. The preserved Version 6 reference is commit `7f12d46b984d07e915b9905853af254a2320906a`.

## 1. Behavior contract

Correctly matching, readable, complete documents are eligible for automatic acceptance. Discrepancies require review; absent or unclear evidence and failed inference must not silently produce an acceptance. Text inside the document is data, not instructions. The scorer checks the expected route and, for acceptances, the normalized required fields and quantities against reference answers.

## 2. Dataset and scoring discipline

- 10 synthetic development cases and 20 synthetic holdout cases (4 eligible clean cases and 16 non-ACCEPT cases).
- The [freeze manifest](../references/freeze_manifest.json) records checksums verified before inference. [evaluate_v3.py](../src/evaluate_v3.py) writes predictions before loading reference labels for scoring.
- The labels are present in the repository; this execution order reduces accidental leakage but does not imply independent custody or prove the developer never inspected the labels.
- All four methods share the same cases and pinned model configuration. The public CORD-v2 sample has 29 eligible receipt totals (one excluded for missing gold), not textbook reconciliations.
- Saved predictions, historical metrics, normalized answers, and [Version 6 provenance](../evidence/v6/provenance.json) are retained separately from new calibration work.

## 3. Historical experiment progression

The retained development results compare the same 10 cases using the recorded routing metric (completed run and expected route match).

| Method | [V1](../results/development/metrics.json) | [V2](../results/development_v2/metrics.json) | [V3](../results/development_v3/metrics.json) |
|---|---:|---:|---:|
| Original single | 10% | 10% | 10% |
| Strong single | 10% | 10% | 10% |
| Structured | 20% | 50% | 60% |
| Verified | 10% | 40% | 90% |

This supports evidence-based iteration, not a claim of generalization. The historical versions were imported into Git together; their retained results do not independently establish the precise chronology of every earlier decision.

## 4. Version 6 operating-point decision

| Method | Accepted / 20 | Correct accepted | Silent errors / 20 | Route accuracy |
|---|---:|---:|---:|---:|
| Original single | 18 | 4/18 | 14 | 20% |
| Strong single | 20 | 4/20 | 16 | 20% |
| Structured | 3 | 3/3 | 0 | 80% |
| Verified | 0 | N/A | 0 | 55% |

[Source: committed Version 6 metrics](../evidence/v6/metrics.json).

- **Silent error rate:** wrongly accepted answers divided by all cases; this includes incorrect fields even when the route itself is correct.
- **Unsafe acceptance rate:** accepted non-ACCEPT reference cases divided by all non-ACCEPT reference cases.
- **Coverage:** accepted cases divided by all cases.
- **Selective accuracy:** correct accepted cases divided by accepted cases; undefined at zero acceptance.
- **Clean-case recall:** correct accepted cases divided by eligible clean cases. Structured = 3/4 (75%); Verified = 0/4 (0%).
- **Routing accuracy:** completed records matching the reference route divided by all cases. Not a substitute for exact field correctness.

Structured did not accept any of the 16 non-ACCEPT cases and correctly accepted 3 of the 4 clean cases. Verified did not accept any textbook case, including three failed inference calls that abstained. More verification did not improve useful coverage on this holdout. Verified correctly accepted 12/12 CORD totals at 12/29 coverage; the single method was correct on 27/28 accepted, at 28/29 coverage. These distinct tasks cannot establish the causal mechanism of a textbook failure. The synthetic-template seal probe, stricter verification, and inference failures warrant controlled future experiments.

## 5. Reproducibility and evaluator tests

The original scorer required normalization fixes after examining holdout outputs. [README_CORRECTIONS.md](../README_CORRECTIONS.md) documents the correction; original predictions and results remain available. The corrected scorer normalizes equivalent output formats, without rerouting the saved predictions. A new untouched holdout should be used to validate future changes.

From a compatible clean checkout with requirements installed:

```bash
python src/verify_project.py
python -m unittest discover -s tests -v
python src/run_all.py --rescore-only evidence/v6/predictions.json
```

The CPU smoke test checks frozen project files and compares the rescored metrics with the published CSV. The dedicated evaluator tests challenge route and answer scoring, zero-acceptance behavior, and prediction-set completeness using isolated fixtures; the saved Version 6 result is also replayed without modifying the input. These are checks of evaluator sensitivity, not a comprehensive mutation-testing framework, or new model evaluations.

For fresh CUDA inference use `python src/run_all.py --download-model` with the pinned model access and compatible GPU. The public Kaggle notebook has private attached inputs: use the independent repository path rather than assuming notebook fork replay works. [CI baseline run](https://github.com/arunkumar0398/bharatgen-patram-track3/actions/runs/51594582490) verifies CPU replay, not new inference.

## 6. Limitations and next steps

Zero observed silent errors is not a guarantee of safety or low real-world error risk. The sample is small and synthetic, the seal check is template-specific, only two document instruction cases were included, and the public receipt-total benchmark addresses a narrower task. The reported operating point is an evidence-based choice for the evaluated sample, not a release guarantee. Next: freeze the corrected evaluator and a new independent holdout before model selection, broaden authorized layouts, run controlled fresh inference comparisons, and establish a human-reviewed feedback loop. There is no demonstrated production evaluation loop or continuous GPU evaluation gate.

Reference: [LangChain, What Is Eval-Driven Development?](https://www.langchain.com/blog/what-is-eval-driven-development).
