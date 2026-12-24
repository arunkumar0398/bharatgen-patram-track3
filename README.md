# BharatGen Patram Track 3

Selective verification of government-school textbook dispatches and receipts using Patram 1.5. The system extracts document fields, checks them deterministically, and routes to accept, review or abstain.

[Two-page write-up](docs/Patram_Track3_Writeup_v6.pdf) · [Demo script](docs/Patram_Track3_Demo_Script_v6.md)

## Fresh evaluation

[Kaggle Version 6](https://www.kaggle.com/code/rudra4shiva/bharatgen-patram-1-5-textbook-reconciliation?scriptVersionId=387406905) contains the fresh GPU run and Patram_Track3_Fresh_Evidence.zip. The notebook is public. The raw predictions, normalized answers, environment, metrics and SHA-256 provenance from that archive are committed in [evidence/v6](evidence/v6/). The CSV summaries reflect the rescored metrics.


**Clean reproduction:** The Kaggle notebook has private attached inputs. To reproduce independently, use this repository’s synthetic `data/` and run `python src/run_all.py --download-model` after installing requirements and configuring model access. The runner restores CORD-v2 separately under its applicable terms.

| Method | Accepted / 20 | Correct / accepted | Silent errors / 20 | Routing accuracy |
|---|---:|---:|---:|---:|
| Original single | 18 | 4/18 | 14 | 20% |
| Strong single | 20 | 4/20 | 16 | 20% |
| Structured | 3 | 3/3 | 0 | 80% |
| Verified | 0 | N/A | 0 | 55% |

**Structured is the recommended textbook operating point.** It accepted 3 of 20 cases, all correct, with 80% routing accuracy. Verified is a stricter ablation with zero coverage, undefined selective accuracy and 55% routing accuracy. It accepted 12 of 29 CORD totals, all correct. Failed calls abstain. Results are from a small synthetic holdout and do not establish general safety. CORD-v2 totals on 29 eligible receipts gave single 27/28 correct accepted and verified 12/12.

## Repository contents

- src/ contains the Patram pipeline, evaluation, scoring and restoration scripts.
- data/ and references/ contain synthetic cases, labels and frozen checksums.
- results/ contains historical runs and their post-evaluation rescoring. These are distinct from the fresh Version 6 metrics in evidence/v6.
- docs/ contains the two-page write-up, demo script and submission checklist.
- ATTRIBUTION.md records model and benchmark sources.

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
