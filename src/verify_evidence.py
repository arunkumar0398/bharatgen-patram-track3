"""Verify the pinned Version 6 evidence files without network access."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINNED = {
    "normalized_answers.json": "b0366b455bd6949760a553418b40d79bf6a2eefb1fb6db53ec97c57614bd3850",
    "predictions.json": "22dbfdb4b8e827612e6bb7ce113b3a1ad396f4eca5333fc3b15dbb07f97d7f8f",
    "metrics.json": "d47345d6a2f48d533639aa4d98e536c2847c209f0bde67e03efa89db1e1377c9",
}
REQUIRED = {"predictions.json", "metrics.json", "normalized_answers.json",
            "cord_predictions.json", "cord_metrics.json", "environment.json",
            "provenance.json", "Patram_Track3_Metrics_v6.csv", "Patram_CORD_Metrics_v6.csv",
            "SHA256SUMS.json"}


def verify_evidence(directory):
    if not all((directory / name).is_file() for name in REQUIRED):
        raise ValueError("Missing required evidence")
    provenance = json.loads((directory / "provenance.json").read_text())
    hashes = provenance["files_sha256"]
    if not {"predictions.json", "metrics.json", "normalized_answers.json",
            "cord_predictions.json", "cord_metrics.json", "environment.json"} <= hashes.keys():
        raise ValueError("Incomplete provenance")
    for name, expected in hashes.items():
        if Path(name).name != name or name in (".", ".."):
            raise ValueError("Invalid evidence path")
        actual = hashlib.sha256((directory / name).read_bytes()).hexdigest()
        if actual != expected or (name in PINNED and expected != PINNED[name]):
            raise ValueError("Evidence checksum mismatch: " + name)


if __name__ == "__main__":
    verify_evidence(ROOT / "evidence/v6")
    print("Version 6 evidence provenance hashes verified.")
