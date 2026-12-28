"""Build a portable read-only evidence viewer from audited repository inputs."""
import base64
import csv
import json
from pathlib import Path
import zipfile

from verify_all_evidence import build_reports, OUTPUT, ROOT


def dataset():
    for name, data in build_reports().items():
        if (OUTPUT / name).read_bytes() != data:
            raise ValueError("Audit report mismatch: " + name)
    source = ROOT / "evidence/v7"
    raw = json.loads((source / "predictions.json").read_text())
    traces = {(m, r["case_id"]): r for m, rows in raw.items() for r in rows}
    cases = {}
    with (source / "cases.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            cid, method = row["case_id"], row["method"]
            case = cases.setdefault(cid, dict(id=cid, scenario=row["scenario"],
                                              layout=row["layout"], gold=row["expected_route"]))
            case[method] = dict(row, trace=traces[method, cid])
    with zipfile.ZipFile(source / "inputs.zip") as archive:
        manifest = json.loads(archive.read("inputs_manifest.json"))
        for cid, case in cases.items():
            case["images"] = {}
            for name, digest in manifest[cid]["images"].items():
                image = archive.read(f"inputs/{cid}/{name}")
                case["images"][name] = [digest, base64.b64encode(image).decode()]
    return dict(cases=list(cases.values()), v6=json.loads((ROOT / "evidence/v6/metrics.json").read_text()),
                v7=json.loads((source / "metrics.json").read_text()),
                csv=(OUTPUT / "case_audit.csv").read_text(),
                provenance=json.loads((source / "capture_manifest.json").read_text()))


if __name__ == "__main__":
    template = Path(__file__).with_name("explorer.html").read_text()
    payload = json.dumps(dataset(), allow_nan=False).replace("<", r"\u003c")
    out = ROOT / "results/explorer.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(template.replace("/*DATA*/", payload), encoding="utf-8")
    print("Open", out)
