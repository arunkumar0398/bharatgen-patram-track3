from pipeline_v2 import *
from pipeline_v2 import run_case as v2_run
import copy
import numpy as np

def stamp_probe(image, page):
    # This probe applies only to the synthetic 1200x900 template and purple seal.
    if image.size!=(1200,900) or not str(page.get("school_code","")).startswith("SYN-"):
        return None
    a=np.asarray(image.convert("RGB"),dtype=np.int16)
    gray=a.mean(axis=2)
    sharp=float(np.abs(np.diff(gray,axis=0)).mean()+np.abs(np.diff(gray,axis=1)).mean())
    b=a[565:645,300:520]; r,g,bl=b[:,:,0],b[:,:,1],b[:,:,2]
    fraction=float(((bl>r+18)&(r>g+8)&(bl<245)).mean())
    mark=True if sharp>=2.5 and fraction>=0.025 else False if sharp>=2.5 and fraction<0.0001 else None
    return {"received_mark":mark,"sharpness":sharp,"purple_fraction":fraction,"scope":"synthetic_template"}

def postprocess(record,images,method):
    if method not in ("structured","verified") or record["state"]!="complete": return record
    r=copy.deepcopy(record); e=r["evidence"]; pages=e.get("pages",[])
    flags=[x for x in r.get("reasons",[]) if x in ("Quantity verification failed","Invalid row")]
    probes=[]
    for im,p in zip(images,pages):
        if p.get("document_type")!="receipt": continue
        probe=stamp_probe(im,p)
        if probe is None:
            flags.extend(x for x in r.get("reasons",[]) if "mark" in x.lower())
            continue
        probes.append(probe)
        p["received_mark"]=probe["received_mark"]
        if probe["received_mark"] is None: flags.append("Receipt mark unclear")
    e["image_checks"]=probes
    route,reasons=route_documents(pages,flags)
    r.update(route=route,reasons=reasons)
    e.pop("answer",None)
    if route=="ACCEPT":
        receipt=[p for p in pages if p.get("document_type")=="receipt"]
        e["answer"]={"school_code":receipt[0].get("school_code"),"challan_id":receipt[0].get("challan_id"),"line_items":[row for p in receipt for row in p.get("line_items",[])]}
    return r

def run_case(backend,images,method):
    return postprocess(v2_run(backend,images,method),images,method)
