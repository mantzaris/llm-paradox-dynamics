"""Verify published study evidence without running inference or re-estimating effects locally."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from detours_preserve import verify as preserve
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/detours"

def check(ok,why):
    if not ok:raise ValueError(why)

def read(name):
    path=OUT/name
    data=path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix==".gz" else data)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def development():
    x=read("acquisition-development.json")
    check(x["count"]==len(x["records"])==8,"pilot acquisitions")
    for a in x["records"]:
        check(a["device"]=="cuda:0" and a["cache"]>0 and a["peak"]<=30_000_000_000 and a["device_bytes"]<=32_000_000_000,"pilot placement")
    for path in sorted(OUT.glob("validation-*.json.gz")):
        v=read(path.name)
        check(v["device"]=="cuda:0","validation device")
        for r in v["cases"]:
            for e in r["evidence"]:
                for s in [e["statement"],e["next"],*e["anchors_exact"]]:
                    check(r["raw"][s["start"]:s["end"]]==s["text"],"validation quote")
                check(e["prefix_sha256"]==sha(r["raw"][:e["cutoff"]].encode()),"validation future blindness")
                check(e["premise"] in r["task"]["prompt"],"validation premise quote")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--git",type=Path)
    args=p.parse_args()
    print("Verified",preserve(args.git),"historical artifacts")
    development()
    print("Verified CUDA acquisition evidence and scripted prefix provenance")
