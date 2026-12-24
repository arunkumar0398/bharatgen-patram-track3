"""Verify frozen documents, source and optional downloaded model files."""
import argparse
import json
from pathlib import Path
from evaluate import ROOT, verify_freeze
from download_model import hash_file

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",action="store_true")
    args=p.parse_args()
    verify_freeze()
    manifest=json.loads((ROOT/"references/workflow_manifest.json").read_text())
    for name,expected in manifest.items():
        assert hash_file(ROOT/name)==expected, "Changed workflow file: "+name
    if args.model:
        spec=json.loads((ROOT/"assets/model_checksums.json").read_text())
        for name,expected in spec["sha256"].items():
            assert hash_file(ROOT/"assets/model"/name)==expected, "Changed model file: "+name
    print("Project checksums verified.")
if __name__=="__main__":
    main()
