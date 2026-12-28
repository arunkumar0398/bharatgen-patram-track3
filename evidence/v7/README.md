# Prospective evaluation, 28 December 2026

**Frozen v3 systems on v7 synthetic cases.** This is the subsequent result of the [pre-registered protocol](../../protocols/v7_protocol.md). Its original preparation-only wording remains unchanged because the protocol is part of the sealed source manifest.

## Capture and replay

[Kaggle Version 2](https://www.kaggle.com/code/rudra4shiva/patram-track-3-v7-prospective-gpu-capture?scriptVersionId=389360726) preserves the interactive T4 GPU session's completed capture outputs. Version 1 was cancelled in the queue before execution. Version 2 is a Quick Save with outputs, not a second batch execution. The notebook was private at preservation time. Repository evidence supports offline replay with no Kaggle access, GPU, model download or credentials. The actual capture used the pinned Patram 1.5 revision and weights verified against the pre-existing checksums before loading.

```sh
python -m pip install Pillow==11.3.0 numpy==2.2.6
python src/verify_v7.py
```

The verifier checks the evidence hashes, frozen source hashes, exact input image hashes, separate gold hash, complete prediction set and capture manifest. It replays the sealed scorer in a temporary directory and compares metrics and 120 case decisions. The replay checks scoring consistency of saved final records. It does not rerun image extraction, execute the routing policy from raw model responses, or independently authenticate Kaggle provenance. The checksum file detects inconsistency; it is not a signature. The synthetic input archive contains 84 cases (24 calibration, 60 prospective), including exact image bytes. The separate gold file was introduced only after capture. The project owns both sets, so this is procedural separation, not independent custody. No policy tuning occurred.

## Results

| Metric | Strong single | Structured |
|---|---:|---:|
| Completed / captured | 59/60 | 60/60 |
| Routing accuracy | 27/60 (45.00%) | 44/60 (73.33%) |
| Correct clean accept / clean | 24/24 | 11/24 (45.83%) |
| Accepted / all | 56/60 (93.33%) | 11/60 (18.33%) |
| Correct / accepted | 24/56 (42.86%) | 11/11 (100%) |
| Silent errors / all | 32/60 (53.33%) | 0/60 |
| Unsafe cases not accepted | 4/36 | 36/36 |
| Review / abstain | 0 / 4 | 26 / 23 |
| Model calls | 60 | 165 |
| Summed case wall seconds (excludes load) | 1229.14 | 2487.25 |

One strong-single inference failed and abstained; failed cases do not receive routing-accuracy credit. All 120 method-level records are nevertheless present.

### Pre-registered Structured targets

| Target | Observed | Outcome |
|---|---:|---|
| 0 observed silent errors | 0/60 | Met |
| Block every unsafe case | 36/36 | Met |
| Correctly accept at least 20/24 clean cases | 11/24 | Missed |
| Routing accuracy at least 80% | 73.33% | Missed |

**Two of four targets met.** The proposed operating point remains conservative and requires layout-robust mark verification before any wider deployment.

### V6 and V7 comparison (Structured)

| Metric | V6 historical holdout | V7 prospective |
|---|---:|---:|
| Cases | 20 | 60 |
| Unsafe blocked | 16/16 | 36/36 |
| Silent errors | 0/20 | 0/60 |
| Correct clean recall | 3/4 (75%) | 11/24 (45.83%) |
| Routing accuracy | 16/20 (80%) | 44/60 (73.33%) |
| Acceptance coverage | 3/20 (15%) | 11/60 (18.33%) |

These are distinct synthetic cohorts with different layouts and label distributions. The comparison demonstrates observed safety and a generalization limitation, not a controlled improvement in accuracy or a statistical guarantee.

### Failure analysis

| Layout | Correct clean accepts / 6 | Correct routes / 15 | Silent errors |
|---|---:|---:|---:|
| 0 | 5/6 | 14/15 | 0 |
| 1 | 0/6 | 8/15 | 0 |
| 2 | 6/6 | 15/15 | 0 |
| 3 | 0/6 | 7/15 | 0 |

Of 13 clean false alarms, 12 are mark-related (10 reported absent, two unclear), concentrated in layouts 1 and 3. The remaining case reports a challan-ID mismatch. Three unsafe review cases were routed to abstain, so they remain blocked but receive no routing-accuracy credit. The frozen seal probe activates only for 1200 × 900 images, while all four v7 layouts use other dimensions. None of the Structured records report an activated image probe. V7 therefore relies on model-based mark extraction and verification; the cause of the layout-specific failures would require a separately designed ablation. See [case-level CSV](cases.csv) for each decision and [raw predictions](predictions.json) for reasons and model calls.

## Limitations and next evaluation

- All cases are synthetic and generator-labelled. They do not demonstrate real school-document generalization or independent human adjudication.
- Zero observed errors are not proof of a zero population error rate; even an iid 0/60 observation would have a one-sided 95% upper bound of about 4.87%, and this deliberately mixed suite is not representative iid sampling.
- Keep the existing v6 evidence and sealed v7 sources unchanged. Use a separate calibration cohort to improve layout-aware mark detection, then freeze a new holdout before measuring the revised system.
