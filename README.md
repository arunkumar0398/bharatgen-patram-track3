# BharatGen Patram Track 3

Selective verification of government-school textbook dispatches and receipts using Patram 1.5. The system extracts document fields, checks them deterministically, and routes to accept, review or abstain.

[Two-page write-up](docs/Patram_Track3_Writeup_v6.pdf) · [Demo script](docs/Patram_Track3_Demo_Script_v6.md)

## Offline evidence explorer

With Python 3.12, run `python -m pip install Pillow==11.3.0 numpy==2.2.6` and then `python src/explore.py`. Open `results/explorer.html` locally. The builder verifies the evidence before embedding the images and recorded outputs. No server, GPU or credentials are required.

Compare V6 and V7 summaries separately. Browse all 60 V7 cases, inspect both methods and their raw calls, filter by layout or failure type, and export the complete audit CSV. Start with **Clean false alarms** to examine the 13 missed clean cases.

## Fresh evaluation

[Kaggle Version 6](https://www.kaggle.com/code/rudra4shiva/bharatgen-patram-1-5-textbook-reconciliation?scriptVersionId=387406905) contains the fresh GPU run and Patram_Track3_Fresh_Evidence.zip. The notebook is public. The raw predictions, normalized answers, environment, metrics and SHA-256 provenance from that archive are committed in [evidence/v6](evidence/v6/). The CSV summaries reflect the rescored metrics.


**Clean reproduction:** The Kaggle notebook has private attached inputs. To reproduce independently, use this repository’s synthetic `data/` and run `python src/run_all.py --download-model` after installing requirements and configuring model access. The runner restores CORD-v2 separately under its applicable terms.

| Method | Accepted / 20 | Correct / accepted | Silent errors / 20 | Routing accuracy |
|---|---:|---:|---:|---:|
| Original single | 18 | 4/18 | 14 | 20% |
| Strong single | 20 | 4/20 | 16 | 20% |
| Structured | 3 | 3/3 | 0 | 80% |
| Verified | 0 | N/A | 0 | 55% |

**Structured is the recommended textbook operating point.** Of 20 synthetic holdout cases, only 4 were eligible for automatic acceptance and 16 were not. The following values are derived from the same [Version 6 metrics](evidence/v6/metrics.json), not a new inference run.

| Metric | Structured | Verified |
|---|---:|---:|
| Unsafe cases not accepted | 16/16 | 16/16 |
| Clean cases correctly accepted | 3/4 | 0/4 |
| Clean-case recall (correctly accepted / eligible clean) | 75% | 0% |
| Overall acceptance coverage | 3/20 (15%) | 0/20 (0%) |
| Silent errors / all cases | 0/20 | 0/20 |
| Routing accuracy | 80% | 55% |
| Failed inference cases | 0 | 3 |
| Model calls | 56 | 91 |

Verified is a stricter ablation with zero textbook acceptance coverage and undefined textbook selective accuracy. Failed calls abstain. The CORD-v2 benchmark measures receipt-total extraction only: single got 27/28 accepted totals correct and verified got 12/12, with 29 eligible receipts. Those results do not establish textbook-reconciliation generalization. Zero observed silent errors on a small synthetic holdout do not establish general safety.

[Eval-driven development methodology and limitations](docs/EVAL_DRIVEN_DEVELOPMENT.md) explains the historical experiments, metric definitions, frozen inputs, post-evaluation scoring correction, and CPU regression verification.

## Repository contents

- src/ contains the Patram pipeline, evaluation, scoring and restoration scripts.
- data/ and references/ contain synthetic cases, labels and frozen checksums.
- results/ contains historical runs and their post-evaluation rescoring. These are distinct from the fresh Version 6 metrics in evidence/v6.
- docs/ contains the two-page write-up, demo script and submission checklist.
- ATTRIBUTION.md records model and benchmark sources.

[Judge reproduction and independent evidence audit](docs/JUDGE_REPRODUCTION.md)

## Reproduce

Run the full evaluation with one command after installing dependencies and obtaining model access.

    python -m pip install -r requirements.txt
    python src/run_all.py --download-model

For an existing model, use `python src/run_all.py --model-dir assets/model`. For CPU-only rescoring, use `python src/run_all.py --rescore-only PATH_TO_PREDICTIONS.json`. The runner writes to results/reproduction by default.

The versioned scripts in src/ are retained for frozen manifest compatibility. The runner selects evaluate_v3 and cord_eval_v2. Historical scripts and results remain available for audit.

## Reproduction details

Use a compatible CUDA GPU and Python environment. Review the pinned model's access terms and remote code before running. Install requirements with `python -m pip install -r requirements.txt`. Set a read-only HF_TOKEN in your environment or Kaggle Secrets. Never commit credentials.

    python src/verify_project.py
    python -m unittest discover -s tests -v
    python src/download_model.py
    python src/verify_project.py --model
    python src/restore_cord.py
    python src/evaluate_v3.py --split holdout --model-dir assets/model --output results/reproduced_holdout
    python src/cord_eval_v2.py --model-dir assets/model

Historical CPU rescore: `python src/rescore_v1.py --output results/rescored_local`. For the fresh run use the Kaggle notebook and its fresh evidence archive. Scoring normalization was corrected after inference. The synthetic seal probe is template-specific. Model weights and CORD images are excluded and restored under their respective terms. See README_CORRECTIONS.md for historical context.

## Prospective evaluation (V7, frozen v3 systems)

A fresh GPU capture of 60 new synthetic cases (24 clean, 36 unsafe) is preserved in [Kaggle Version 2](https://www.kaggle.com/code/rudra4shiva/patram-track-3-v7-prospective-gpu-capture?scriptVersionId=389360726) (private notebook, interactive execution saved with outputs). The exact inputs, separate gold, raw predictions, metrics, provenance and case-level decisions are committed in [evidence/v7](evidence/v7/README.md).

| Method | Silent errors / 60 | Unsafe blocked / 36 | Correct clean accepts / 24 | Routing accuracy |
|---|---:|---:|---:|---:|
| Strong single | 32 | 4 | 24 | 45.00% |
| Structured | 0 | 36 | 11 | 73.33% |

Structured met the two pre-registered safety targets and missed both utility targets (20/24 clean acceptance and 80% routing accuracy). It accepted 11/60 and all 11 were correct. Mark-related false alarms concentrated in layouts 1 and 3. No policy was changed. The two cohorts are synthetic and differ in layout and label mix, so zero observed errors do not establish real-world safety.

CPU-only verification: `python src/verify_v7.py` after installing Pillow and NumPy. See the [frozen protocol](protocols/v7_protocol.md) and [V6 case-level audit](docs/audit-v6/README.md). The original two-page write-up remains the V6 submission document.

### Independent V7 raw-response replay

After the GPU capture, an additive CPU audit re-executes the frozen policy from all 225 recorded model responses on the archived inputs, reproducing all 120 method-case decisions (including the recorded parse failure). An independent scorer verifies the published metrics and case ledger. Run `python src/verify_all_evidence.py`; see [integrity scope and limitations](docs/EVIDENCE_INTEGRITY.md) and [derived audit reports](results/audit_v7/). This is cached-response replay, not fresh model inference or independent capture authentication.
