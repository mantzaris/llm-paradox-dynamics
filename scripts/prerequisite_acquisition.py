"""Verify closed acquisition shards without inspecting interim scientific outcomes."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/prerequisites"
def sha(b):
    return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("model",choices=["qwen","gemma"]);p.add_argument("count",type=int,choices=[32,64,96,128]);a=p.parse_args()
    manifest=(OUT/"registration.json").read_bytes()
    gate=json.loads((OUT/"gate.json").read_bytes())
    if sha(manifest)!=gate["sha256"]:raise ValueError("Registration checksum")
    m=json.loads(manifest);rows=[r for r in m["schedule"] if r["model"]==a.model][:a.count]
    rawdir=Path(os.environ["STUDY_DATA_ROOT"])/"targets";accepted=[]
    for r in rows:
        path=rawdir/(r["id"]+".json.gz");marker=path.with_suffix(".sha256")
        if not marker.is_file():raise SystemExit("Acquisition pending for "+r["id"])
        b=path.read_bytes();q=json.loads(gzip.decompress(b));h=sha(b)
        if (h!=marker.read_text().strip() or q["raw_sha256"]!=sha(q["raw"].encode()) or q["task"]["prompt"]!=m["tasks"][r["prompt_sha256"]]["prompt"] or q["cap"]!=m["protocol"]["target_cap"] or
            q["seed"]!=r["seed"] or q["device"]!="cuda:0" or q["cache_tensors_checked"]<=0 or q["peak_reserved_bytes"]>m["protocol"]["allocation_bytes"]):
            raise ValueError("Failed generation provenance "+r["id"])
        accepted.append(dict(id=r["id"],seed=r["seed"],raw_sha256=q["raw_sha256"],shard_sha256=h,source=q["parent_source_commit"]))
    dst=OUT/"checkpoints"/f"acquisition-{a.model}-{a.count}.json";dst.parent.mkdir(parents=True,exist_ok=True)
    payload=dict(model=a.model,registration_sha256=gate["sha256"],n=len(accepted),attempts=accepted)
    with tempfile.NamedTemporaryFile(mode="w",dir=dst.parent,delete=False) as f:
        f.write(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n");name=f.name
    Path(name).replace(dst)
    print("Verified",len(accepted),"closed",a.model,"targets including native device and ancestry.")
if __name__=="__main__":main()
