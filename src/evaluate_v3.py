"""Run inference before opening labels. Use --split development or holdout."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import time
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]

def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_freeze():
    manifest=json.loads((ROOT/"references/freeze_manifest.json").read_text())
    for name,expected in manifest.items():
        p=ROOT/name
        if not p.is_file() or sha(p)!=expected:
            raise RuntimeError("Frozen file changed: "+name)

def canonical_answer(answer):
    if not isinstance(answer,dict) or not isinstance(answer.get("line_items"),list):
        return None
    norm=lambda v: " ".join(str(v).split()).casefold() if v is not None else ""
    ids=tuple(norm(answer.get(k)) for k in ("school_code","challan_id"))
    rows=[]
    for row in answer["line_items"]:
        if not isinstance(row,dict) or type(row.get("qty")) is not int:
            return None
        attrs=tuple(norm(row.get(k)) for k in ("book_code","title","class","language","edition"))
        if not all(attrs): return None
        rows.append((attrs,row["qty"]))
    return (ids,tuple(sorted(rows))) if all(ids) and rows else None

def score(records,labels):
    total=len(labels)
    accepted=[r for r in records if r["route"]=="ACCEPT"]
    right=sum(labels[r["case_id"]]["route"]=="ACCEPT"
              and canonical_answer(r.get("evidence",{}).get("answer")) is not None
              and canonical_answer(r["evidence"]["answer"])==canonical_answer(labels[r["case_id"]].get("answer"))
              for r in accepted)
    unsafe=sum(v["route"]!="ACCEPT" for v in labels.values())
    clean=sum(v["route"]=="ACCEPT" for v in labels.values())
    wrong=len(accepted)-right
    reviewed=sum(r["route"]=="SEND_FOR_REVIEW" for r in records)
    abstained=sum(r["route"]=="ABSTAIN" for r in records)
    false_alarms=sum(labels[r["case_id"]]["route"]=="ACCEPT" and r["route"]!="ACCEPT" for r in records)
    ratio=lambda a,b: a/b if b else None
    return {"total":total,"completed":sum(r["state"]=="complete" for r in records),
        "failed":sum(r["state"]!="complete" for r in records),
        "routing_accuracy":ratio(sum(r["state"]=="complete" and r["route"]==labels[r["case_id"]]["route"] for r in records),total),
        "accepted":len(accepted),"coverage":ratio(len(accepted),total),
        "accuracy_on_accepted":ratio(right,len(accepted)),
        "silent_errors":wrong,"unsafe_cases":unsafe,"silent_error_rate":ratio(wrong,total),
        "wrong_among_accepted":ratio(wrong,len(accepted)),
        "unsafe_accept_rate":ratio(sum(labels[r["case_id"]]["route"]!="ACCEPT" for r in accepted),unsafe),
        "reviewed":reviewed,"abstained":abstained,"review_or_abstain_rate":ratio(reviewed+abstained,total),
        "false_alarms":false_alarms,"clean_cases":clean,"false_alarm_rate":ratio(false_alarms,clean),
        "seconds":sum(r["seconds"] for r in records),
        "model_calls":sum(len(r["calls"]) for r in records)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=["development","holdout"],required=True)
    p.add_argument("--model-dir",type=Path,required=True)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    verify_freeze()
    from pipeline_v3 import Patram,run_case
    manifest=json.loads((ROOT/"model_manifest.json").read_text())
    backend=Patram(args.model_dir,manifest)
    out=args.output or ROOT/"results"/args.split
    out.mkdir(parents=True,exist_ok=True)
    cases=sorted((ROOT/"data"/args.split).iterdir())
    methods=["single_original","single_strong","structured","verified"]
    all_results={m:[] for m in methods}
    for case in cases:
        images=[]
        for name in ("dispatch.png","receipt.png"):
            if (case/name).is_file():
                with Image.open(case/name) as im: images.append(im.convert("RGB"))
        for method in methods:
            result=run_case(backend,images,method)
            result["case_id"]=case.name
            all_results[method].append(result)
            print(case.name,method,result["state"],result["route"],flush=True)
    dump(out/"predictions.json",all_results)
    # Labels are opened only after inference has completed and predictions are saved.
    labels=json.loads((ROOT/"references/labels.json").read_text())[args.split]
    metrics={m:score(rows,labels) for m,rows in all_results.items()}
    dump(out/"metrics.json",metrics)
    with (out/"comparison.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["case_id","scenario","expected"]+methods)
        for i,case in enumerate(cases):
            writer.writerow([case.name,labels[case.name]["scenario"],labels[case.name]["route"]]
                            +[all_results[m][i]["route"] for m in methods])
    versions={}
    for package in ["torch","transformers","bitsandbytes","accelerate","Pillow","datasets"]:
        try: versions[package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError: versions[package]="missing"
    dump(out/"environment.json",{"python":platform.python_version(),"packages":versions,
         "gpu":backend.device_name,"gpu_memory_gib":backend.memory_gib,"model":manifest,
         "freeze_manifest_sha256":sha(ROOT/"references/freeze_manifest.json"),
         "timing":"Wall time per case and per model call, excludes model load"})
    print(json.dumps(metrics,indent=2))
if __name__=="__main__":
    main()
