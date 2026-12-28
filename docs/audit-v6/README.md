# Version 6 evidence card

Source: pinned saved prediction records, independently scored; no fresh inference.

| Method | Correct/accepted | Unsafe routes accepted | Model calls | Wall seconds | Median case seconds |
|---|---:|---:|---:|---:|---:|
| single_original | 4/18 | 14/16 | 20 | 260.5 | 12.5 |
| single_strong | 4/20 | 16/16 | 20 | 236.0 | 12.1 |
| structured | 3/3 | 0/16 | 56 | 548.7 | 28.9 |
| verified | N/A (0 accepted) | 0/16 | 91 | 670.7 | 36.3 |

Timing excludes model loading. No monetary cost is inferred.

## Case-level findings

- HOL-01: Structured abstains with dispatch incomplete page coverage. The saved dispatch page number is a string; this is a diagnostic lead, not proof of causation.
- HOL-19: Structured detects a quantity difference but abstains due to page coverage. Gold route is review. Both single baselines incorrectly accept.
- HOL-20: Structured abstains for missing/unrecognized documents. Both single baselines incorrectly accept.
- Verified accepts none, reviews 6, abstains on 14 and has 3 failed inference cases. Its selective accuracy is undefined.

See [cases.csv](cases.csv) for all 80 decisions and [confusion.csv](confusion.csv) for route confusion. Matrix counts include failed-state safe routes; published routing accuracy requires completed inference.

## Limitations

The historical normalization was corrected after output inspection. Zero observed errors in 20 synthetic cases does not establish real-world safety. Under iid sampling, the one-sided 95% zero-event upper bound is 13.9% over all 20 cases and 63.2% over the three accepted cases. The sampling assumption is not established. Public receipt totals are a separate task.
