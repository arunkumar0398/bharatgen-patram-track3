# Judge reproduction guide

From the repository root, using Python 3.12 and a virtual environment:

```bash
python -m pip install Pillow==11.3.0 numpy==2.2.6
python src/verify_project.py
python src/verify_evidence.py
python src/verify_audit.py
python -m unittest discover -s tests -v
python src/run_all.py --rescore-only evidence/v6/predictions.json
python src/audit_v6.py --predictions evidence/v6/normalized_answers.json --labels references/labels.json --output results/audit_v6/decisions.json
python src/evidence_report.py results/audit_v6/decisions.json
```

The independent scorer consumes normalized saved answers. It checks routing and
accepted answer equality independently of the original scoring function.
The original runner separately normalizes and scores saved predictions.
Neither CPU path reruns image extraction or verifies the correctness of the
reference labels. For fresh model inference follow the GPU instructions in README.

## Expected results

| Method | Accepted | Silent errors | Routing accuracy |
|---|---:|---:|---:|
| Strong single | 20/20 | 16/20 | 20% |
| Structured | 3/20 | 0/20 | 80% |
| Verified | 0/20 | 0/20 | 55% |

Structured correctly accepts 3/4 eligible clean cases and blocks 16/16
non-ACCEPT cases. Its 15% overall acceptance limits automation. Verified
selective accuracy is undefined. The Structured confusion matrix, with rows
expected and columns predicted in ACCEPT, SEND_FOR_REVIEW, ABSTAIN order, is
[[3,0,1],[0,8,2],[0,1,5]].

## Interpretation

Zero errors in 20 cases has a one-sided 95% binomial upper bound of 13.9%
under independent identically distributed sampling. The synthetic stress set
does not establish that sampling assumption. The analogous bound for 0/3
accepted cases is 63.2%. These bounds do not establish production safety.
The scorer normalization was corrected after reviewing historical outputs.
The public CORD benchmark concerns receipt totals, a different task. The
purple-seal probe is specific to the synthetic template. A fresh independent
holdout is needed for stronger claims.

The linkage check derives normalized answers from saved raw prediction records using the existing normalization procedure, then compares independent scores for all four methods against the pinned metrics. It checks saved records, including saved extraction outputs, and does not replay model calls.
