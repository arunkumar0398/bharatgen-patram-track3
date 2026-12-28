# Prospective textbook benchmark, v7 data / frozen v3 systems

Status: prepared, not evaluated. No new Patram result is claimed.

Two frozen systems only: strong single and Structured, using historical v3 source, pinned NF4 Patram revision and the corrected v6 scoring procedure. This is an evaluation of existing systems, not a v7 model or policy. Use exact supplied images; the generator is reproducible in the original font/Pillow environment but rendering may differ elsewhere.

24 calibration pairs (12 clean, 6 review, 6 abstain) across layouts 0/1. No policy tuning is planned. Prospective: 60 distinct generated base cases, 24 clean, 18 review and 18 abstain, balanced 15 cases per layout across four new page structures with varied column order, document dimensions and header/footer placement. Layouts 2/3 do not occur in calibration. Review covers short/excess, class/language/edition/school/challan mismatch, absent receipt mark and injected shortage. Abstain covers missing receipt, severe blur, crop, erased field blocks (glare and overwritten block), and missing receipt with injected instruction. Damage labels are generator-defined, not independently human-adjudicated. Receipt/dispatch pair is the unit. Synthetic data only; no personal data. Unique base IDs and image hashes are checked, not perceptual independence.

Primary targets for Structured: 0 observed silent errors, 36/36 non-ACCEPT blocked, >=20/24 correctly accepted clean pairs, >=80% routing accuracy. Report actual outcomes, including failures, model calls and timing. No probability guarantee. 0/60 would have a 4.87% one-sided 95% iid upper bound; this deliberately mixed synthetic benchmark does not establish representative iid sampling.

The input-only bundle has no gold labels. Keep the separate gold file out of the GPU environment until predictions and capture hashes exist. The generator, seed and gold digest are public and the same project owns both inputs and labels; this is procedural separation, not independent custody or proof of blinding. Do not tune on these cases. Any changed policy needs a new holdout. Failed or interrupted runs remain partial and are not final; a fresh capture requires a separate output directory. No inference in this repository yet.

From root, with the sealed input ZIP extracted to BUNDLE and the pinned weights available:

```sh
python src/v7/run_prospective.py check --bundle BUNDLE
python src/v7/run_prospective.py capture --bundle BUNDLE --model-dir MODEL_DIR --output /kaggle/working/prospective_run
```

After capture, retrieve the execution directory, then use the separate gold file on CPU:

```sh
python src/v7/run_prospective.py score --bundle BUNDLE --gold GOLD_JSON --output prospective_run
```

Do not commit credentials, private inputs or an incomplete run as evaluated evidence.
