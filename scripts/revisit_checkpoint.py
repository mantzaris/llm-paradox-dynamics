"""Verify a finished target batch without opening any review labels."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def receipt(records):
    rows=sorted(({k:x[k] for k in ("id","seed","raw_sha256","prompt_sha256")} for x in records),key=lambda x:x["id"])
    return sha(json.dumps(rows,sort_keys=True,separators=(",",":")).encode())

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["round1","round2","confirm"]);p.add_argument("model",choices=["qwen","gemma"])
    p.add_argument("--family",choices=["logical","emotional","mixed"]);a=p.parse_args()
    if a.family and a.split!="confirm":p.error("Family receipts cover the frozen held-out schedule")
    result_dir=Path(__file__).resolve().parents[1]/"results/revisit"
    registered={}
    if a.split=="confirm":
        registered={z["id"]:z for z in json.loads((result_dir/"confirmation-prompts.json").read_bytes())
                    if z["model"]==a.model and (a.family is None or z["family"]==a.family)}
    root=Path(os.environ["STUDY_DATA_ROOT"])/"responses";records=[]
    for marker in sorted(root.glob(a.split+"-*.json.sha256")):
        path=marker.with_suffix(".gz");binary=path.read_bytes()
        if sha(binary)!=marker.read_text().strip():raise ValueError("Changed archive shard")
        x=json.loads(gzip.decompress(binary))
        if x["model"]!=a.model:continue
        if a.family and x["family"]!=a.family:continue
        if x["split"]!=a.split or sha(x["raw"].encode())!=x["raw_sha256"] or sha(x["prompt"].encode())!=x["prompt_sha256"]:raise ValueError("Target text digest")
        if (x["device"]!="cuda:0" or x["peak_reserved_bytes"]>30_000_000_000 or x["device_used_bytes"]>32_000_000_000
            or len(x["tokens"])!=x["n_output"] or not x["cache_tensors_checked"]):raise ValueError("Invalid generation receipt")
        records.append(x)
    n=24 if a.family else 72 if a.split=="confirm" else 36
    if len(records)!=n:raise ValueError(f"Only {len(records)} of {n} registered responses have closed")
    if a.split=="confirm":
        if {r["id"] for r in records}!=set(registered):raise ValueError("Held-out acquisition differs from the frozen register")
        for r in records:
            plan=registered[r["id"]]
            if (r["seed"],r["prompt_sha256"],r["cap"])!=(plan["seed"],plan["prompt_sha256"],plan["budget"]):
                raise ValueError("Held-out target bytes, seed or budget differ from the frozen register")
    group={"split":a.split,"model":a.model,"responses":n,"digest":receipt(records)}
    name="acquisition-"+a.split+"-"+a.model+".json"
    if a.family:
        group["family"]=a.family
        name="family-"+a.split+"-"+a.model+"-"+a.family+".json"
    dest=result_dir/name
    data=json.dumps(group,sort_keys=True,indent=2)+"\n"
    if dest.exists() and dest.read_text()!=data:raise ValueError("Prior acquisition receipt differs")
    dest.write_text(data)
    print("Verified target batch",a.split,a.model,n,group["digest"])
