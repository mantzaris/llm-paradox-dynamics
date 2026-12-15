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

def registered():
    m=read("registration.json")
    for name,h in m["source"].items():check(sha((ROOT/name).read_bytes())==h,"registered source "+name)
    check(len(m["tasks"])==72 and len(m["schedule"])==288 and len({r["id"] for r in m["schedule"]})==288,"held-out schedule")
    for key,t in m["tasks"].items():
        check(sha(t["prompt"].encode())==key and all(p in t["prompt"] for p in t["premises"].values()),"registered premises")
        check(t["structure"] in m["protocol"]["heldout"],"held-out structure")
    for name,h in m["gate_evidence"].items():check(sha((OUT/name).read_bytes())==h,"registered audit "+name)
    check(read(m["validation_file"])["passed"] and sha((OUT/m["validation_file"]).read_bytes())==m["validation_sha256"],"untouched audit")
    pilot=read("branch-pilot.json.gz")
    for c in pilot["cuts"]:
        relatives=[a for a in pilot["answers"] if a["parent"]==c["parent"]]
        check({a["arm"] for a in relatives}=={"intact","neutral","fresh"},"pilot triplet")
        check(len(c["neutral_tokens"])==len(c["passage_tokens"])==c["end_token"]-c["start_token"],"pilot native length")
        check(len({a["seed"] for a in relatives})==1 and all(a["cap"]==m["protocol"]["answer_cap"] for a in relatives),"pilot common budget")
    if (OUT/"gate.json").exists():check(read("gate.json")["registration_sha256"]==sha((OUT/"registration.json").read_bytes()),"published gate")

def acquisitions():
    m=read("registration.json")
    for model in ("qwen","gemma"):
        name="acquisition-confirmation-"+model+".json";profile="native-effort-"+model+".json"
        if not (OUT/name).exists():continue
        raw=read(name)["records"];expected=[r["id"] for r in m["schedule"] if r["model"]==model]
        check([r["id"] for r in raw]==expected and len(raw)==144,"Complete "+model+" acquisition order")
        check(all(r["cache"]>0 and r["peak"]<=30_000_000_000 and r["device_bytes"]<=32_000_000_000 and r["device"]=="cuda:0" for r in raw),"Native acquisition placement")
        if (OUT/profile).exists():
            obj=read(profile);s=obj["all"]
            check(obj["acquisition_sha256"]==sha((OUT/name).read_bytes()) and obj["device"]=="cuda:0","Native profile input")
            check(s["n"]==144 and s["tokens"]==sum(r["tokens"] for r in raw) and s["cap"]==sum(r["stop"]=="cap" for r in raw) and s["eos"]+s["cap"]==144,"Native profile accounting")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--git",type=Path)
    p.add_argument("--archive",type=Path)
    args=p.parse_args()
    print("Verified",preserve(args.git),"historical artifacts")
    development()
    if (OUT/"registration.json").exists():registered();acquisitions()
    if (OUT/"entry-snapshot.json").exists():
        snap=read("entry-snapshot.json");check(snap["device"]=="cuda:0" and snap["entry"]["counts"]["n"]==288,"Held-out entry snapshot")
        for name,h in snap["inputs"].items():check(sha((OUT/name).read_bytes())==h,"Entry snapshot source "+name)
        if (OUT/"summary.json").exists():check(snap["entry"]==read("summary.json")["entry"],"Final and interim entry estimates differ")
    if (OUT/"same-move-twins.json.gz").exists() or (OUT/"eligibility.json").exists():
        from detours_release_checks import paired_design
        paired_design()
    if (OUT/"final-decisions.json.gz").exists() and (OUT/"branch-transcripts.json.gz").exists():
        from detours_release_checks import final_answer_evidence
        final_answer_evidence(args.archive)
    if (OUT/"summary.json").exists():
        from detours_release_checks import complete,external,remote_history
        complete()
        if args.git:remote_history(args.git)
        if args.archive:external(args.archive,args.git)
    elif args.archive and (OUT/"entry-confirmation.json.gz").exists():
        from detours_release_checks import entry_archive
        entry_archive(args.archive)
    print("Verified CUDA acquisition evidence and scripted prefix provenance")
