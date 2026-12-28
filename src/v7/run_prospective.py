"""Capture and score the frozen two-method prospective benchmark separately."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
METHODS = ("single_strong", "structured")
SEAL = ROOT / "protocols/v7_seal.json"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


def check(bundle):
    seal = json.loads(SEAL.read_text())
    for name, expected in seal["source_sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"Changed frozen source: {name}")
    manifest_path = bundle / "inputs_manifest.json"
    if digest(manifest_path) != seal["manifest_sha256"]:
        raise ValueError("Manifest mismatch")
    manifest = json.loads(manifest_path.read_text())
    groups, hashes = set(), set()
    for cid, spec in manifest.items():
        if Path(cid).name != cid or cid in (".", "..") or spec["base_group_id"] in groups:
            raise ValueError("Invalid or duplicate group")
        groups.add(spec["base_group_id"])
        images = spec["images"]
        if set(images) not in ({"dispatch.png"}, {"dispatch.png","receipt.png"}):
            raise ValueError("Invalid image list")
        if {p.name for p in (bundle/"inputs"/cid).iterdir()} != set(images):
            raise ValueError("Unexpected or missing image")
        for name, expected in images.items():
            if expected in hashes or digest(bundle/"inputs"/cid/name) != expected:
                raise ValueError("Duplicate or changed image")
            hashes.add(expected)
    selected = {k:v for k,v in manifest.items() if v["split"]=="prospective"}
    if len(selected)!=60 or len(manifest)!=84:
        raise ValueError("Unexpected case count")
    return selected, seal


def capture(bundle, model_dir, output):
    cases, seal = check(bundle)
    # Verify the existing pinned model files before loading GPU weights.
    for name, expected in json.loads((ROOT/"assets/model_checksums.json").read_text())["sha256"].items():
        h=hashlib.sha256()
        with (model_dir/name).open("rb") as f:
            for block in iter(lambda:f.read(8*1024*1024), b""): h.update(block)
        if h.hexdigest()!=expected:
            raise ValueError(f"Model checksum mismatch: {name}")
    from PIL import Image
    from pipeline_v3 import Patram, run_case
    import platform
    import importlib.metadata
    output.mkdir(parents=True,exist_ok=False)
    backend=Patram(model_dir,json.loads((ROOT/"model_manifest.json").read_text()))
    dump(output/"environment.json",{"python":platform.python_version(),"gpu":backend.device_name,
          "gpu_memory_gib":backend.memory_gib,"packages":{k:importlib.metadata.version(k) for k in ("torch","transformers","bitsandbytes","accelerate","Pillow")}})
    result={m:[] for m in METHODS}
    for cid,spec in sorted(cases.items()):
        images=[]
        for name in ("dispatch.png","receipt.png"):
            if name in spec["images"]:
                with Image.open(bundle/"inputs"/cid/name) as im: images.append(im.convert("RGB"))
        for method in METHODS:
            row=run_case(backend,images,method); row["case_id"]=cid
            result[method].append(row)
            dump(output/"partial_predictions.json",result)
            print(cid,method,row["state"],row["route"],flush=True)
    dump(output/"predictions.json",result)
    dump(output/"capture_manifest.json",{"predictions_sha256":digest(output/"predictions.json"),
         "seal_sha256":digest(SEAL),"cases":60,"methods":list(METHODS)})
    (output/"partial_predictions.json").unlink()


def score(bundle, gold_path, output):
    cases, seal = check(bundle)
    if digest(gold_path)!=seal["gold_sha256"]:
        raise ValueError("Gold mismatch")
    preds=output/"predictions.json"
    receipt=json.loads((output/"capture_manifest.json").read_text())
    if receipt!={"predictions_sha256":digest(preds),"seal_sha256":digest(SEAL),"cases":60,"methods":list(METHODS)}:
        raise ValueError("Incomplete or changed capture")
    labels=json.loads(gold_path.read_text())
    gold={k:labels[k] for k in cases}
    raw=json.loads(preds.read_text())
    if set(raw)!=set(METHODS): raise ValueError("Wrong method set")
    from evaluate_v3 import score as legacy_score
    from rescore_v1 import normalize_record
    results={}
    for method, rows in raw.items():
        ids=[row["case_id"] for row in rows]
        if len(ids)!=60 or set(ids)!=set(cases): raise ValueError("Incomplete predictions")
        results[method]=legacy_score([normalize_record(r,method) for r in rows],gold)
    dump(output/"metrics.json",results)
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["check","capture","score"])
    p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--model-dir",type=Path)
    p.add_argument("--gold",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.action=="check": print("Validated",len(check(a.bundle)[0]),"prospective cases")
    elif a.action=="capture": capture(a.bundle,a.model_dir,a.output)
    else: score(a.bundle,a.gold,a.output)
