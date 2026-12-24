"""Restore excluded CORD images against the already frozen manifest."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def restore(folder, loader=None):
    folder = Path(folder)
    spec = json.loads((folder / "manifest.json").read_text())
    if digest((folder / "labels.json").read_bytes()) != spec["labels_sha256"]:
        raise ValueError("CORD labels checksum mismatch")
    entries = spec["entries"]
    missing = []
    seen = set()
    for entry in entries:
        name, ident = entry["image"], entry["id"]
        if not isinstance(ident, str) or not ident.isdecimal() or name != f"{ident}.png" or name in seen:
            raise ValueError("Invalid or duplicate CORD image entry")
        seen.add(name)
        path = folder / name
        if path.exists():
            if digest(path.read_bytes()) != entry["sha256"]:
                raise ValueError(f"CORD image checksum mismatch: {name}")
        else:
            missing.append(entry)
    if not missing:
        return 0
    if loader is None:
        try:
            from datasets import load_dataset
        except ImportError as exc:
            raise RuntimeError("CORD restoration requires datasets. Install requirements.txt first.") from exc
        loader = load_dataset
    dataset = loader(spec["dataset"], revision=spec["revision"], split=spec["split"])
    restored = 0
    for entry in missing:
        image = dataset[int(entry["id"])]["image"].convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        data = buffer.getvalue()
        if digest(data) != entry["sha256"]:
            raise ValueError(f"Restored CORD image checksum mismatch: {entry['image']}")
        # Write only verified bytes. Replace atomically on the same filesystem.
        path = folder / entry["image"]
        temp = path.with_suffix(".png.tmp")
        temp.write_bytes(data)
        temp.replace(path)
        restored += 1
    return restored

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path, default=ROOT / "assets/cord")
    args = parser.parse_args()
    print("Restored CORD images:", restore(args.folder))
