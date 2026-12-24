"""Download pinned gated weights into the project assets directory."""
import hashlib
import json
import os
from pathlib import Path
from evaluate import ROOT, dump

def hash_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(8*1024*1024),b""): h.update(block)
    return h.hexdigest()

def main():
    from huggingface_hub import snapshot_download, HfApi
    manifest=json.loads((ROOT/"model_manifest.json").read_text())
    token=os.environ.get("HF_TOKEN")
    if not token:
        try:
            from kaggle_secrets import UserSecretsClient
            token=UserSecretsClient().get_secret("HF_TOKEN")
        except Exception:
            raise SystemExit("Set HF_TOKEN in the environment or Kaggle Secrets.") from None
    dest=ROOT/"assets"/"model"
    dest.mkdir(parents=True,exist_ok=True)
    snapshot_download(manifest["model"],revision=manifest["revision"],local_dir=str(dest),
        token=token,ignore_patterns=["assets/**","examples/**","vllm_patch/**"])
    info=HfApi().model_info(manifest["model"],revision=manifest["revision"],token=token,files_metadata=True)
    assert info.sha==manifest["revision"], "Unexpected model revision"
    files={}
    for sibling in info.siblings:
        p=dest/sibling.rfilename
        if not p.is_file(): continue
        digest=hash_file(p)
        lfs=getattr(sibling,"lfs",None)
        expected=getattr(lfs,"sha256",None) if lfs else None
        if expected and digest!=expected: raise RuntimeError("Model checksum mismatch: "+sibling.rfilename)
        files[sibling.rfilename]=digest
    if not any(n.endswith(".safetensors") for n in files):
        raise RuntimeError("No model weights found")
    dump(ROOT/"assets"/"model_checksums.json",{"revision":info.sha,"sha256":files})
    print("Pinned model downloaded and checksums recorded:",dest)
if __name__=="__main__":
    main()
