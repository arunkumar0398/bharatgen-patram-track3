# Track 3 — scoring and restoration corrections

The original frozen sources, manifests, predictions and metrics are retained.
These additions are post-evaluation fixes. No model inference or holdout tuning was performed.

## Rescore without a GPU

From this directory, install Pillow if needed, then run

    python src/rescore_v1.py
    python -m unittest discover -s tests -v
    python src/verify_project.py

Corrected results are written to results/rescored_v1. The original
results/holdout_v3 files remain unchanged. The rescorer accepts flat or nested
single-step answers and converts decimal integer quantity strings for all methods.
It retains original routes and error states. An invalid or absent answer cannot
count as correct. Silent errors are wrong accepted answers divided by all cases.

| Method | Accepted | Correct accepted | Silent errors / 20 |
|---|---:|---:|---:|
| Single original | 16 | 4 | 12 |
| Single strong | 20 | 4 | 16 |
| Structured | 2 | 2 | 0 |
| Verified | 2 | 2 | 0 |

The correction was designed after inspecting the holdout. Treat it as a
post-evaluation rescore, and retain the original metrics for transparency.
The verified method's 100% selective accuracy is based on only two acceptances.

## Restore CORD and reproduce

Use Python with the packages in requirements.txt, a compatible CUDA PyTorch
installation, and network access. Follow the Patram provider's access terms.
Set a read-only HF_TOKEN in the environment or Kaggle Secrets. Never put it in
source files. The model loader uses trust_remote_code; review the pinned model
repository before running it.

    python -m pip install -r requirements.txt
    python src/verify_project.py
    python src/download_model.py
    python src/verify_project.py --model
    python src/restore_cord.py
    python src/cord_eval_v2.py --model-dir assets/model --prepare-only
    python src/evaluate_v3.py --split holdout --model-dir assets/model --output results/reproduced_holdout
    python src/cord_eval_v2.py --model-dir assets/model

The CORD restorer downloads the pinned dataset revision only when images are
missing. It verifies the frozen label and image hashes and refuses mismatched
bytes. The original selection and labels remain unchanged. PNG serialization
can vary by Pillow version, so use the pinned version. The CORD evaluation
measures final total extraction only. The image files and gated model weights
are intentionally excluded from this package.

The original src/cord_eval.py and frozen workflow manifests remain unchanged.
Use src/cord_eval_v2.py for clean reproduction. Its default result directory
is results/cord, so preserve the original output before running it. Model
inference can vary with hardware and library versions.

## Verification scope

Unit tests use a local synthetic dataset loader to exercise restoration,
checksum failures and reuse. The actual CORD download and fresh CUDA inference
require a network-enabled environment. See VALIDATION.txt for what ran locally.
