# Track 3 reproduction

Use a CUDA GPU and install requirements.txt. Set HF_TOKEN to a read-only token authorized for the pinned Patram repository. Run from the extracted project root.

    python src/verify_project.py
    python src/download_model.py
    python src/verify_project.py --model
    python src/evaluate_v3.py --split holdout --model-dir assets/model --output results/holdout_v3
    python src/cord_eval.py --model-dir assets/model

Verify references/workflow_v3_manifest.json before running. The Kaggle notebook includes development runs and the frozen holdout procedure. Model weights and CORD images are fetched from pinned revisions and are excluded from this archive.

V3 uses Patram extraction and targeted queries with deterministic routing. The visual seal check is restricted to the synthetic 1200x900 template and purple stamps. Other layouts retain model-based checks. This narrow check needs validation on real documents. Failed calls count as incorrect. Selective accuracy is null when nothing is accepted. Silent error rate counts accepted answers with an incorrect route or extracted answer, divided by all cases. Unsafe accept rate counts accepted non-ACCEPT cases divided by all non-ACCEPT cases. CORD reports total extraction on 29 labelled receipts, with one missing gold excluded.
