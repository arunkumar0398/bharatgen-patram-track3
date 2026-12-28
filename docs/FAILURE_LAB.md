# V7 failure analysis

Run `python src/failure_lab.py` to verify the paired report. The report uses
saved predictions and gold after the prospective run. It is exploratory.
See [paired cases](../results/failure_lab/paired.csv) and
[summary](../results/failure_lab/summary.json).

Across 60 pairs, Structured preserved 11 correct baseline approvals and
deferred 13. It blocked all 32 wrong baseline approvals. The baseline had
one inference failure. A uniform random sample of 11 of the 56 baseline
approvals has 6.29 expected wrong approvals. This analytical reference uses
the observed labels for the error count and does not represent a trained
confidence policy.

## Shared omissions

A synthetic unit test demonstrates that the frozen router can accept two
matching incomplete extractions when both printed totals are absent. A second
test demonstrates rejection when an available total exposes the omission.
These fixtures exercise policy behavior and do not measure the frequency of
this failure in real documents.

For a future candidate, require independently verified table completeness
and readable totals where available. Test shared omissions and missing totals
on new document pairs. Capture blind rereads and evaluate on a fresh holdout
after freezing the candidate. V7 remains exposed development evidence for
any subsequent policy changes.

## Receipt-mark bottleneck (post-hoc)

The following counterfactuals replace only the receipt-mark value and remove
the mark-specific uncertainty flags, keeping the saved extraction and other
routing rules. No new model calls were made.

| Mark treatment | Correct routes / 60 | Correct approvals / 24 clean | Wrong approvals |
| --- | ---: | ---: | ---: |
| Frozen Structured | 44 | 11 | 0 |
| First extraction only | 35 | 10 | 0 |
| Assume mark present | 56 | 23 | 2 |
| Assume mark present except labelled signature scenario | 58 | 23 | 0 |

The last row uses scenario labels; it is an exploratory diagnostic, not a
deployable policy, a formal upper bound, or prospective evidence. Ignoring the
mark creates two unsafe approvals and is not recommended. A new candidate must
verify marks without access to labels, and be tested on new independent cases.
