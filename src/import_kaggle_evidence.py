"""Import allowlisted Version 6 evidence from the public Kaggle output."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import kagglehub

ROOT = Path(__file__).resolve().parents[1]
HANDLE = "rudra4shiva/bharatgen-patram-1-5-textbook-reconciliation/versions/6"
FILES = {
    "results/holdout_v3/predictions.json": "predictions.json",
    "results/holdout_v3/environment.json": "environment.json",
    "results/rescored_fresh/metrics.json": "metrics.json",
    "results/rescored_fresh/normalized_answers.json": "normalized_answers.json",
    "results/cord/metrics.json": "cord_metrics.json",
    "results/cord/predictions.json": "cord_predictions.json",
}


def main():
    archive = Path(kagglehub.notebook_output_download(
        HANDLE, path="Patram_Track3_Fresh_Evidence.zip"))
    if not archive.is_file():
        raise RuntimeError(f"Expected a ZIP file, got {archive}")
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    payloads = {}
    with ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError("Corrupt evidence archive")
        for source, target in FILES.items():
            info = z.getinfo(source)
            if info.file_size > 10_000_000:
                raise ValueError(f"Unexpected size: {source}")
            data = z.read(source)
            json.loads(data)
            payloads[target] = data
    metrics = json.loads(payloads["metrics.json"])
    expected = {"single_original": (18, 14), "single_strong": (20, 16),
                "structured": (3, 0), "verified": (0, 0)}
    if any((metrics[k]["accepted"], metrics[k]["silent_errors"]) != v
           for k, v in expected.items()):
        raise ValueError("Version 6 metrics do not match the published report")
    dest = ROOT / "evidence/v6"
    dest.mkdir(parents=True, exist_ok=True)
    for name, data in payloads.items():
        (dest / name).write_bytes(data)
    provenance = {"kaggle_handle": HANDLE, "archive": archive.name,
                  "archive_sha256": archive_sha,
                  "files_sha256": {name: hashlib.sha256(data).hexdigest()
                                   for name, data in payloads.items()}}
    (dest / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print("Imported verified Version 6 evidence:", ", ".join(payloads))


if __name__ == "__main__":
    main()
